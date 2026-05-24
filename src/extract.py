# src/extract.py

import logging
import requests
import pandas as pd
from typing import Optional, Union
from pathlib import Path
import os

path = Path(__file__).resolve().parents[1]
os.chdir(path)

# Configurar un logger local para el módulo
logger = logging.getLogger(__name__)

def query_elsevier_metadata(
    query: str, 
    api_key: str, 
    count: int = 10, 
    start: int = 0, 
    date_range: Optional[str] = None, 
    sort_by: Optional[str] = None
) -> pd.DataFrame:
    """
    EXTRACT: Realiza una búsqueda en la API de Elsevier (Scopus) y devuelve los metadatos de los artículos en un DataFrame.
    
    Parámetros:
    - query (str): Consulta avanzada Scopus (ej. TITLE-ABS-KEY(...)).
    - api_key (str): Clave API de Elsevier para autenticación.
    - count (int): Número de artículos a recuperar por petición (máx 100).
    - start (int): Índice de inicio para paginación.
    - date_range (str, opcional): Rango de años, ej: '2018-2023' o '2023'.
    - sort_by (str, opcional): Campo de ordenamiento (ej. '-citedby-count', '-coverDate').
    
    Retorna:
    - pd.DataFrame: DataFrame de pandas con los metadatos normalizados de los artículos.
    """
    url = 'https://api.elsevier.com/content/search/scopus'
    
    headers = {
        'X-ELS-APIKey': api_key,
        'Accept': 'application/json'
    }
    
    params = {
        'query': query,
        'count': count,
        'start': start
    }
    
    # Agregar parámetros opcionales si se proporcionan
    if date_range:
        params['date'] = date_range
        
    if sort_by:
        params['sort'] = sort_by
    
    logger.info(f"Buscando en Scopus con query: '{query}'...")

    if sort_by: 
        logger.info(f"Ordenando resultados por: {sort_by}")
    
    try:
        response = requests.get(url, headers=headers, params=params, timeout=15)
        
        if response.status_code == 200:
            data = response.json()
            entries = data.get('search-results', {}).get('entry', [])
            
            if not entries:
                logger.info("No se encontraron resultados en la consulta de metadatos.")
                return pd.DataFrame()
                
            metadata_list = []
            for entry in entries:
                # Detectar si es Open Access de forma segura
                is_open_access = entry.get('openaccessFlag', False)
                if 'openaccess' in entry and not is_open_access:
                    is_open_access = entry['openaccess'] in [1, '1', True]
                    
                # Extracción segura de metadatos
                metadata = {
                    'title': entry.get('dc:title', 'Sin título'),
                    'doi': entry.get('prism:doi', 'Sin DOI'),
                    'publicationName': entry.get('prism:publicationName', 'Desconocido'),
                    'coverDate': entry.get('prism:coverDate', ''),
                    'creator': entry.get('dc:creator', 'Desconocido'),
                    'citedby_count': int(entry.get('citedby-count', 0)),
                    'open_access': is_open_access,
                    'article_type': entry.get('subtypeDescription', ''),
                    'url': entry.get('prism:url', '')
                }
                metadata_list.append(metadata)
                
            logger.info(f"¡Se recuperaron {len(metadata_list)} registros exitosamente!")
            return pd.DataFrame(metadata_list)
            
        else:
            logger.error(f"Error en la consulta Scopus. Código de estado: {response.status_code}")
            logger.debug(f"Detalle del error Scopus: {response.text}")
            return pd.DataFrame()
            
    except requests.exceptions.RequestException as e:
        logger.error(f"Falla de red o de timeout al consultar Scopus: {e}")
        return pd.DataFrame()

def fetch_elsevier_raw_content(
    doi: str, 
    api_key: str, 
    inst_token: Optional[str] = None, 
    formato: str = "xml"
) -> Optional[Union[bytes, dict]]:
    """
    EXTRACT: Descarga el contenido full-text crudo de un artículo desde la API de Elsevier usando su DOI.
    
    Parámetros:
    - doi (str): Identificador de Objeto Digital (DOI) del artículo.
    - api_key (str): Clave API de Elsevier para autenticación.
    - inst_token (str, opcional): Token institucional si se realiza la consulta desde red autorizada.
    - formato (str): Formato del contenido a solicitar ("xml" o "json").
    
    Retorna:
    - bytes/dict/None: El contenido crudo en bytes (para XML) o diccionario (para JSON), o None si falla.
    """
    url = f"https://api.elsevier.com/content/article/doi/{doi}"
    
    headers = {
        "X-ELS-APIKey": api_key,
        "Accept": "text/xml" if formato == "xml" else "application/json"
    }
    
    if inst_token:
        headers["X-ELS-Insttoken"] = inst_token

    logger.info(f"Consultando Elsevier API para el DOI: {doi}...")
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        
        if response.status_code == 200:
            logger.info(f"¡Descarga exitosa de Elsevier para DOI {doi}!")
            return response.content if formato == "xml" else response.json()
            
        elif response.status_code == 403:
            logger.warning(f"Error 403 en DOI {doi}: Acceso Denegado. Requiere Open Access o red institucional.")
        elif response.status_code == 404:
            logger.warning(f"Error 404 en DOI {doi}: El DOI no fue encontrado en la base de datos de Elsevier.")
        else:
            logger.error(f"Error {response.status_code} en DOI {doi}: {response.text}")
            
    except requests.exceptions.RequestException as e:
        logger.error(f"Falla de red al intentar descargar DOI {doi}: {e}")

    return None