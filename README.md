# Monitor de Precios — Almacenes Éxito (CI/CD con GitHub Actions y Render)

## 1. Introducción
Aplicación web desarrollada en **Flask** que extrae, normaliza y visualiza precios y porcentajes de descuento de **televisores** y **audífonos** publicados en Almacenes Éxito (`exito.com`, arquitectura VTEX). El proyecto implementa un flujo DevOps completo de **Integración Continua (CI)** y **Despliegue Continuo (CD)** mediante **GitHub Actions**, empaquetado en contenedor **Docker** y desplegado en **Render**.

* **Repositorio en GitHub:** https://github.com/Yovany2025/evidencia3_scraping_devops
* **Aplicación en producción (Render):** https://monitor-precios-exito.onrender.com

## 2. Estructura del proyecto

    evidencia3_scraping_devops/
    ├── .github/
    │   └── workflows/
    │       └── ci_cd.yml            # Pipeline CI/CD en GitHub Actions
    ├── data/
    │   └── productos_exito.csv      # Dataset estructurado de respaldo (separador ;)
    ├── templates/
    │   └── index.html               # Interfaz web responsiva con filtros y métricas
    ├── app.py                       # Servidor web Flask y rutas HTTP
    ├── webscraping_exito.py         # Extracción híbrida (JSON-LD + API VTEX) y limpieza
    ├── test_scraping.py             # Suite de 5 pruebas unitarias con pytest
    ├── Dockerfile                   # Imagen ligera Python 3.11 + Gunicorn
    ├── requirements.txt             # Dependencias del proyecto
    └── README.md                    # Documentación técnica del repositorio

## 3. Instalación
1. Clonar el repositorio e ingresar al directorio:
   `git clone https://github.com/Yovany2025/evidencia3_scraping_devops.git && cd evidencia3_scraping_devops`
2. Crear y activar un entorno virtual de Python 3.11:
   - Windows (PowerShell): `python -m venv .venv; .venv\Scripts\Activate.ps1`
   - Linux / macOS: `python3 -m venv .venv && source .venv/bin/activate`
3. Instalar las dependencias requeridas:
   `pip install -r requirements.txt`

## 4. Uso
* **Ejecutar el servidor web en entorno local:** `python app.py` y abrir `http://127.0.0.1:5000` en el navegador para consultar métricas estadísticas, filtrar por categoría (`televisores` o `audifonos`) o actualizar datos bajo demanda.
* **Ejecutar análisis estático y pruebas unitarias:** `flake8 --max-line-length=100 webscraping_exito.py app.py test_scraping.py` y `pytest -v`.

## 5. Automatización (CI/CD con GitHub Actions)
El flujo definido en `.github/workflows/ci_cd.yml` se activa automáticamente en cada `push` o `pull_request` sobre la rama `main`:
1. **Job `ci` (Integración Continua):** Levanta una máquina virtual `ubuntu-latest` con Python 3.11, instala dependencias, valida el estándar PEP 8 con `flake8` y ejecuta las pruebas automatizadas con `pytest`. Si alguna validación falla, el pipeline bloquea el despliegue.
2. **Job `cd` (Despliegue Continuo):** Se ejecuta únicamente si `ci` finaliza con éxito (`needs: ci`) en la rama `main`, enviando una petición `POST` autenticada al secreto `RENDER_DEPLOY_HOOK` para reconstruir y publicar la nueva versión en Render.

## 6. Despliegue en la nube (Docker + Render)
La aplicación se empaqueta mediante el `Dockerfile` basado en `python:3.11-slim` y se sirve en producción con **Gunicorn** escuchando dinámicamente en la variable de entorno `${PORT:-10000}`. En Render se deshabilitó la opción *Auto-Deploy* (`Off`) para garantizar que únicamente las versiones aprobadas por GitHub Actions pasen a producción.