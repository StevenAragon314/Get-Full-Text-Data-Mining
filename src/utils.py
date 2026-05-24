# src/utils.py

import os
import glob
import json
import logging
from typing import Set

from pathlib import Path

path = Path(__file__).resolve().parents[1]
os.chdir(path)

from src.config import DATA_DIR, BASE_DIR, DATA_NAME

# Configurar un logger local para el módulo
logger = logging.getLogger(__name__)

def sync_downloaded_articles(folder_name: str, cache_file: str) -> Set[str]:
    """
    Sincroniza el estado local de los artículos ya descargados.
    
    Escanea la carpeta de salida procesada para extraer los DOIs de los archivos JSON existentes,
    los fusiona con el archivo de caché histórico, actualiza dicho caché físicamente en disco
    y retorna el conjunto completo de DOIs únicos ya procesados.
    
    Parámetros:
    - folder_name (str): Carpeta (relativa a DATA_DIR) donde se guardan los JSON procesados.
                         Ej: "processed/ArticlesFromElSevier"
    - cache_file (str): Nombre del archivo de caché JSON. Ej: "unique_dois_adult_text.json"
    
    Retorna:
    - Set[str]: Conjunto en memoria con todos los DOIs únicos ya descargados.
    """
    processed_dir = DATA_DIR / folder_name
    cache_dir = DATA_DIR / 'cache'
    cache_path = cache_dir / cache_file
    
    # Crear carpetas necesarias si no existen
    processed_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    
    existing_dois: Set[str] = set()
    
    # Intentar cargar los DOIs desde el caché histórico
    if cache_path.exists():
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                historical_list = json.load(f)
                if isinstance(historical_list, list):
                    existing_dois = set(historical_list)
                    logger.info(f"Caché cargado exitosamente: {len(existing_dois)} DOIs históricos detectados.")
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"El archivo de caché {cache_file} estaba vacío o corrupto. Se inicializará vacío. Detalle: {e}")
            
    # Escanear la carpeta procesada para detectar posibles nuevos JSON agregados manualmente o por fallos previos
    json_pattern = str(processed_dir / "*.json")
    found_files = glob.glob(json_pattern)
    logger.info(f"Escaneando artículos locales en {processed_dir}... Se encontraron {len(found_files)} archivos JSON.")
    
    new_dois_found = 0
    for file_path in found_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                doi = data.get("metadata", {}).get("doi")
                if doi and doi not in existing_dois:
                    existing_dois.add(doi)
                    new_dois_found += 1
        except Exception as e:
            logger.error(f"Error al leer/analizar el archivo {file_path}: {e}")
            
    if new_dois_found > 0:
        logger.info(f"Se sincronizaron {new_dois_found} DOIs nuevos desde los archivos físicos locales.")
        
    # persistir el caché actualizado en el disco de manera atómica/segura
    try:
        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(list(existing_dois), f, indent=4, ensure_ascii=False)
        logger.info(f"Caché de DOIs actualizado y guardado en: {cache_path}")
    except IOError as e:
        logger.error(f"No se pudo guardar el archivo de caché actualizado: {e}")
        
    return existing_dois

def check_downloaded_articles(analyze_path: str, save_to_file: str = "unique_dois.json") -> Set[str]:
    """
    Función de compatibilidad heredada (Legacy).
    
    Busca artículos JSON en 'analyze_path', lee sus DOIs, los cruza con la lista guardada en
    'save_to_file' (bajo '{BASE_DIR}/{DATA_NAME}/Unique DOIs/'), actualiza la lista y retorna el conjunto.
    
    Parámetros:
    - analyze_path (str): Ruta al directorio a escanear.
    - save_to_file (str): Nombre del archivo JSON para guardar los resultados.
    
    Retorna:
    - Set[str]: Conjunto de DOIs detectados.
    """
    logger.info(f"[Legacy] Iniciando check_downloaded_articles sobre {analyze_path}...")
    
    rutas_first = glob.glob(os.path.join(analyze_path, '*.json'))
    existing_dois = set()
    
    # Definir ruta física del archivo de índice heredado
    historico_dir = BASE_DIR / DATA_NAME / "Unique DOIs"
    historico_path = historico_dir / save_to_file
    
    if historico_path.exists():
        try:
            with open(historico_path, 'r', encoding='utf-8') as f:
                lista_historica = json.load(f)
                existing_dois = set(lista_historica)
                logger.info(f"[Legacy] Índice cargado: {len(existing_dois)} DOIs previos.")
        except Exception as e:
            logger.warning(f"[Legacy] No se pudo leer el archivo legacy de índice: {e}")

    nuevos_encontrados = 0
    for ruta in rutas_first:
        try:
            with open(ruta, 'r', encoding='utf-8') as f:
                datos = json.load(f)
                doi = datos.get("metadata", {}).get("doi")
                if doi and doi not in existing_dois:
                    existing_dois.add(doi) 
                    nuevos_encontrados += 1
        except Exception as e:
            logger.error(f"[Legacy] Error leyendo {ruta}: {e}")

    if save_to_file:
        try:
            historico_dir.mkdir(parents=True, exist_ok=True)
            with open(historico_path, 'w', encoding='utf-8') as f:
                json.dump(list(existing_dois), f, indent=4, ensure_ascii=False)
            logger.info(f"[Legacy] Terminada actualización legacy. {nuevos_encontrados} DOIs nuevos.")
            logger.info(f"[Legacy] Total DOIs únicos guardados en '{DATA_NAME}/Unique DOIs/{save_to_file}': {len(existing_dois)}")
        except Exception as e:
            logger.error(f"[Legacy] Error guardando índice legacy en {historico_path}: {e}")
            
    return existing_dois