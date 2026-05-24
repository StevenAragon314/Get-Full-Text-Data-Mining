# src/pipeline.py

import json
import logging
import time
from pathlib import Path
import os
from typing import Optional

path = Path(__file__).resolve().parents[1]
os.chdir(path)

from src.config import (
    API_KEY, 
    DATA_DIR
)

from src.extract import query_elsevier_metadata, fetch_elsevier_raw_content
from src.transform import parse_and_save_xml_to_rag
from src.utils import sync_downloaded_articles

# Configurar un logger local para el módulo
logger = logging.getLogger(__name__)

def run_elsevier_etl_pipeline(
    format_type: str = "adult_text", 
    folder_name: str = "AdultData", 
    count: int = 100, 
    per_page: int = 100,
    query_wants: Optional[str] = None,
    query_not_wants: Optional[str] = None,
    query_in: Optional[str] = None,
    date_range: Optional[str] = None
) -> None:
    """
    Orquestador principal (Pipeline) que coordina las fases de Extracción,
    Transformación y Carga (ETL) para la literatura científica de Elsevier.
    
    Parámetros:
    - format_type (str): Identificador del tipo de formato o filtro utilizado (para nombres de caché y checkpoints).
    - folder_name (str): Carpeta dentro de 'data/processed' donde se guardarán los resultados finales.
    - count (int): Cantidad de artículos a descargar por cada página de metadatos (máx 100).
    - per_page (int): Número máximo de páginas a iterar (paginación total).
    - query_wants (str, opcional): Términos que queremos incluir en la búsqueda (ej. "human gut microbiome").
    - query_not_wants (str, opcional): Términos que queremos excluir (ej. "animal*").
    - query_in (str, opcional): Palabra clave en el título/resumen/keys (ej. "adult").
    - date_range (str, opcional): Rango de años de publicación (ej. "2018-2023").
    """
    logger.info("=== Iniciando Pipeline ETL de Elsevier (Orquestador Principal) ===")
    
    # Validación inicial de credenciales de API
    if not API_KEY or API_KEY == "tu_clave_api_aqui":
        logger.error("No se ha configurado la API key de Elsevier en el archivo .env. Por favor, configúrala antes de ejecutar.")
        logger.info("=== Pipeline ETL Cancelado ===")
        return

    # Definición de rutas utilizando Pathlib a partir de DATA_DIR
    checkpoint_path = DATA_DIR / 'cache' / f'checkpoint_{format_type}.json'
    cache_filename = f'unique_dois_{format_type}.json'
    processed_folder = DATA_DIR / 'processed' / folder_name
    
    # Recuperar estado del progreso previo (Checkpoint) para resiliencia ante cortes
    start_from_page = 0
    if checkpoint_path.exists():
        try:
            with open(checkpoint_path, 'r', encoding='utf-8') as f:
                start_from_page = json.load(f).get('last_page', 0)
            logger.info(f"Checkpoint detectado. Retomando ejecución desde la página {start_from_page}.")
        except Exception as e:
            logger.error(f"No se pudo leer el checkpoint anterior. Iniciando paginación desde cero. Detalle: {e}")

    try:
        # Sincronizar estado local actualizando el caché de DOIs únicos
        logger.info("Sincronizando estado local de descargas de forma segura...")
        existing_dois = sync_downloaded_articles(
            folder_name=f"processed/{folder_name}", 
            cache_file=cache_filename
        )
        
        # Resolver valores a utilizar (priorizando parámetros de función, sino los de config.py/.env)
        wants = query_wants if query_wants is not None else ''
        not_wants = query_not_wants if query_not_wants is not None else ''
        q_in = query_in if query_in is not None else ''
        
        # Construcción dinámica de la consulta avanzada Scopus
        full_query = (
            f'TITLE-ABS-KEY({wants}) AND '
            f'TITLE-ABS-KEY({q_in}*) AND '
            f'PUBLISHER("Elsevier") AND '
            f'DOCTYPE(ar) AND '
            f'NOT TITLE-ABS-KEY({not_wants})'
        )

        logger.info(f"Query Scopus construida: {full_query}")
        if date_range:
            logger.info(f"Rango de fechas especificado desde parámetros: {date_range}")
        logger.info(f"Se omitirán los {len(existing_dois)} DOIs ya descargados localmente.")

        # Bucle principal de paginación (Extracción por bloques masivos)
        for page in range(start_from_page, per_page):
            current_start = page * count
            logger.info(f"Procesando bloque de paginación: Página {page} (Índice de item inicial: {current_start})")
            
            # --- FASE DE EXTRACCIÓN (Paso A): Obtener metadatos y DOIs de la página actual ---
            df_metadata = query_elsevier_metadata(
                query=full_query, 
                api_key=API_KEY, 
                count=count, 
                start=current_start, 
                date_range=date_range,
                sort_by="-citedby-count"
            )

            if df_metadata.empty:
                logger.info(f"Paginación agotada o sin resultados en la página {page}. Finalizando extracción.")
                break

            # Iterar sobre los DOIs recuperados en la página actual
            dois_procesados_pagina = 0
            for doi in df_metadata["doi"]:
                if doi == 'Sin DOI' or not doi:
                    continue
                    
                if doi in existing_dois:
                    logger.debug(f"El DOI {doi} ya se encuentra procesado localmente. Omitiendo.")
                    continue
                    
                # --- FASE DE EXTRACCIÓN (Paso B): Descargar el XML crudo desde la API ---
                raw_xml = fetch_elsevier_raw_content(doi=doi, api_key=API_KEY, formato="xml")
                
                if raw_xml is None:
                    logger.warning(f"No se pudo obtener el contenido XML para el DOI {doi}. Saltando al siguiente.")
                    continue
                    
                # --- FASE DE TRANSFORMACIÓN Y CARGA (Load): Parsear XML y guardar JSON RAG ---
                success = parse_and_save_xml_to_rag(
                    raw_xml=raw_xml, 
                    doi=doi, 
                    output_folder=processed_folder
                )
                
                if success:
                    # Añadir al conjunto en memoria para evitar descargas duplicadas en la misma corrida
                    existing_dois.add(doi)
                    dois_procesados_pagina += 1
                else:
                    logger.warning(f"El proceso de transformación/carga falló para el DOI {doi}.")
                    
                # Rate limiting controlado para respetar las políticas de la API y evitar bloqueos (500ms)
                time.sleep(0.5)

            # Actualizar checkpoint de manera segura al completar cada página
            checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
            with open(checkpoint_path, 'w', encoding='utf-8') as f:
                json.dump({'last_page': page + 1}, f, indent=4)
            logger.info(f"Página {page} completada y registrada de forma segura. {dois_procesados_pagina} nuevos DOIs procesados en esta página.")
                    
    except Exception as e:
        logger.critical(f"Error crítico no controlado en el orquestador principal del pipeline: {e}", exc_info=True)
    finally:
        logger.info("=== Pipeline ETL Finalizado ===")