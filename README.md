# 🔬 Automated Elsevier Data Pipeline for Advanced RAG Architectures

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Scopus API](https://img.shields.io/badge/Elsevier-API-FF6600?style=for-the-badge&logo=elsevier&logoColor=white)](https://dev.elsevier.com/)
[![Framework](https://img.shields.io/badge/Architecture-ETL--Modular-E34F26?style=for-the-badge)](https://en.wikipedia.org/wiki/Extract,_transform,_load)

Este repositorio contiene un **Pipeline ETL (Extract, Transform, Load) de grado de producción** diseñado para automatizar la extracción masiva, la normalización y la estructuración de literatura científica desde la API de Elsevier (Scopus & ScienceDirect). 

El objetivo principal de este sistema es servir como motor de ingesta automatizado para **arquitecturas RAG (Retrieval-Augmented Generation) Agénticas**, transformando el XML académico crudo en esquemas JSON altamente estructurados con metadatos clínicos, contenido seccionado y extracción jerárquica de tablas.

Desarrollo llevado acabo con: Microbiomics Lab 🦠 - Universidad de Costa Rica 🌻

---

## 🏗️ Arquitectura del Sistema (Patrón Modular)

El proyecto está estructurado bajo principios de código limpio (*Clean Code*) y diseño modular, separando estrictamente la configuración, las fases operativas de datos y la orquestación:

```text
elsevier_etl_project/
│
├── data/                       # Almacén de datos (Ignorado en control de versiones)
│   ├── processed/              # JSONs estructurados y listos para sistemas RAG
│   └── cache/                  # Control de estado (Checkpoints e índices de DOIs)
│
├── src/                        # Código fuente modular
│   ├── __init__.py             # Inicializador del módulo Python
│   ├── config.py               # Centralización de variables de entorno y constantes
│   ├── extract.py              # Cliente de la API de Scopus y descargas de red (HTTP)
│   ├── transform.py            # Parser semántico (BeautifulSoup XML) y serialización
│   ├── utils.py                # Sincronización local y auditoría de archivos
│   └── pipeline.py             # Director de orquesta y controlador de paginación (ETL)
│
├── logs/                       # Trazabilidad del sistema (Logging continuo)
│   └── elsevier_etl_pipeline.log
│
├── .env                        # Credenciales confidenciales (API Keys/Tokens)
├── .gitignore                  # Políticas de exclusión de Git
├── requirements.txt            # Dependencias del entorno de producción
└── README.md                   # Documentación técnica del sistema
```
