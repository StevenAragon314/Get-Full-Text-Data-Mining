# main.py

import logging
import sys
from src.pipeline import run_elsevier_etl_pipeline
from src.config import BASE_DIR

def setup_logging():
    # Definir el directorio de logs en la raíz del proyecto
    log_dir = BASE_DIR / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file_path = log_dir / 'pipeline_run.log'

    # Formato profesional para los logs
    log_format = logging.Formatter(
        fmt='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Configurar el logger raíz
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # Evitar duplicidad de manejadores si ya existen configuraciones
    if not root_logger.handlers:
        # Manejador para consola (Stream)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(log_format)
        console_handler.setLevel(logging.INFO)
        root_logger.addHandler(console_handler)

        # Manejador para archivo físico (File)
        file_handler = logging.FileHandler(log_file_path, encoding='utf-8')
        file_handler.setFormatter(log_format)
        file_handler.setLevel(logging.INFO)
        root_logger.addHandler(file_handler)

    logging.info(f"Sistema de logging configurado. Archivo de registro guardado en: {log_file_path}")

def main():
    # Inicializar logs
    setup_logging()
    
    logger = logging.getLogger("main")
    logger.info("=== Iniciando ejecutable principal (main.py) ===")
    logger.info(f"Directorio de ejecución del proyecto: {BASE_DIR}")
    
    # =========================================================================
    # VARIABLES OPCIONALES PARA PERSONALIZAR LA BÚSQUEDA
    # =========================================================================
    QUERY_WANTS = '"human gut microbiome" OR "human gut microbiota"'
    QUERY_NOT_WANTS = 'animal*'
    QUERY_IN = 'adult'
    DATE_RANGE = '2018-2023'

    try:
        # Ejecutar el pipeline de Elsevier
        run_elsevier_etl_pipeline(
            format_type='adult_text', 
            folder_name="ArticlesFromElSevier", 
            count=10, 
            per_page=2,
            query_wants=QUERY_WANTS,
            query_not_wants=QUERY_NOT_WANTS,
            query_in=QUERY_IN,
            date_range=DATE_RANGE
        )

    except KeyboardInterrupt:
        logger.warning("Ejecución abortada manualmente por el usuario (Ctrl+C).")
    except Exception as e:
        logger.critical(f"Excepción fatal no controlada durante la ejecución: {e}", exc_info=True)
    finally:
        logger.info("=== Fin de la ejecución de main.py ===")

if __name__ == '__main__':
    main()