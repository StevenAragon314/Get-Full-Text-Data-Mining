# src/config.py

import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno desde el archivo .env
load_dotenv()

# =========================================================================
# RUTAS BASE Y ESTRUCTURADAS
# =========================================================================
# Directorio raíz del proyecto
BASE_DIR = Path(__file__).resolve().parents[1]

# Directorio principal de datos
DATA_NAME = "data"
DATA_DIR = BASE_DIR / DATA_NAME

# Carpeta de salida para documentos
OUTPUT_FOLDER_NAME = f"{DATA_NAME}/RAG_Data"
OUTPUT_FOLDER_PATH = BASE_DIR / OUTPUT_FOLDER_NAME

# =========================================================================
# CONFIGURACIÓN DE LA API Y CONSULTAS SCOPUS
# =========================================================================
# Soporta tanto API_KEY_ELSEVIER
API_KEY = os.getenv("API_KEY_ELSEVIER")

api_key = API_KEY
path = BASE_DIR
FILE_FIRST = "Data_/AdultData"
output_folder_path = OUTPUT_FOLDER_PATH
output_folder_name = OUTPUT_FOLDER_NAME