# src/transform.py

import json
import logging
from bs4 import BeautifulSoup
from pathlib import Path

# Configurar un logger local para el módulo
logger = logging.getLogger(__name__)

def parse_and_save_xml_to_rag(raw_xml: bytes, doi: str, output_folder: Path) -> bool:
    """
    TRANSFORM & LOAD: Parsea el XML crudo descargado de Elsevier, extrae el texto, metadatos y 
    tablas estructuradas, y genera un documento JSON estandarizado y optimizado para sistemas RAG.
    
    Parámetros:
    - raw_xml (bytes): El contenido crudo en formato XML.
    - doi (str): El Identificador del Objeto Digital (DOI) del artículo.
    - output_folder (Path): Instancia de Path de Pathlib que define dónde se guardará el archivo final.
    
    Retorna:
    - bool: True si la transformación y carga física fue exitosa, False en caso de error.
    """
    try:
        # Se requiere la librería lxml para parsear XML adecuadamente en bs4
        soup = BeautifulSoup(raw_xml, "xml")
        
        # --- Extracción de Metadatos ---
        title_tag = soup.find('dc:title')
        title = title_tag.text.strip() if title_tag else 'Sin título'
        
        creators = soup.find_all('dc:creator')
        author_string = ", ".join([c.text.strip() for c in creators]) if creators else 'Autores desconocidos'
        
        journal_tag = soup.find('prism:publicationName')
        journal_title = journal_tag.text.strip() if journal_tag else 'Revista desconocida'
        
        date_tag = soup.find('prism:coverDate')
        pub_date = date_tag.text.strip() if date_tag else 'Fecha desconocida'
        pub_year = pub_date.split("-")[0] if "-" in pub_date else pub_date
        
        # --- Extracción de Contenido (Texto por Secciones) ---
        content_data = {}
        
        abstract_tag = soup.find('ce:abstract')
        if abstract_tag:
            content_data["Abstract"] = abstract_tag.text.strip()
        
        for sec in soup.find_all('ce:section'):
            sec_title_tag = sec.find('ce:section-title')
            sec_title = sec_title_tag.text.strip() if sec_title_tag else 'Sección sin nombre'
            
            paragraphs = [p.text.strip() for p in sec.find_all('ce:para')]
            sec_text = " ".join(paragraphs)
            
            if sec_text.strip():
                content_data[sec_title] = sec_text
                
        # --- Extracción de Tablas Estructuradas ---
        tables_list = []
        for table in soup.find_all('ce:table'):
            label_tag = table.find('ce:label')
            label = label_tag.text.strip() if label_tag else 'Sin label'
            
            caption_tag = table.find('ce:caption')
            caption = caption_tag.text.strip() if caption_tag else 'Sin caption'
            
            table_rows = []
            for row in table.find_all('row'):
                row_data = [entry.text.strip() for entry in row.find_all('entry')]
                if row_data:
                    table_rows.append(row_data)
                    
            tables_list.append({
                "label": label,
                "caption": caption,
                "data": table_rows
            })

        # --- Construcción del Documento RAG Semántico ---
        rag_document = {
            "metadata": {
                "doi": doi,
                "title": title,
                "authorString": author_string,
                "pubYear": pub_year,
                "journalTitle": journal_title,
                "pubType": "research-article", 
                "firstPublicationDate": pub_date
            },
            "content": content_data,
            "tables": tables_list
        }
        
        # --- Fase de Carga (Save / Load) ---
        # Asegurar un nombre de archivo válido reemplazando caracteres de ruta en el DOI
        safe_doi_name = doi.replace('/', '_').replace('\\', '_')
        output_file_path = output_folder / f"elsevier_{safe_doi_name}.json"
        
        # Crear los directorios padres si no existen
        output_file_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file_path, "w", encoding="utf-8") as f:
            json.dump(rag_document, f, ensure_ascii=False, indent=4)
            
        logger.info(f"Artículo transformado exitosamente y guardado como: {output_file_path.name}")
        return True

    except Exception as e:
        logger.error(f"Error parseando o guardando el artículo con DOI {doi}: {e}", exc_info=True)
        return False