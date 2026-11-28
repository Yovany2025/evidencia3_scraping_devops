# Monitor de Precios — Almacenes Éxito (CI/CD con GitHub Actions)

Aplicación web en **Flask** que extrae, limpia y visualiza precios y descuentos de **televisores** y **audífonos** publicados en Almacenes Éxito (`exito.com`, plataforma VTEX), integrada con un pipeline de Integración Continua (CI) y Entrega Continua (CD) mediante **GitHub Actions** y desplegada con **Docker** en **Render**.

## Estructura del proyecto
- `webscraping_exito.py`: Extracción híbrida (JSON-LD + API VTEX), limpieza con `pandas` y cálculo de métricas.
- `app.py` y `templates/index.html`: Interfaz web interactiva con filtro por categoría y actualización bajo demanda.
- `test_scraping.py`: Suite de pruebas unitarias con `pytest`.
- `Dockerfile`: Empaquetado de la aplicación en contenedor ligero Python 3.11.
- `.github/workflows/ci_cd.yml`: Flujo automatizado de linting (`flake8`), pruebas (`pytest`) y despliegue continuo en Render.