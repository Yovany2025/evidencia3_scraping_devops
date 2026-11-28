# -*- coding: utf-8 -*-
"""Pruebas unitarias para el módulo de scraping y la app Flask."""

from bs4 import BeautifulSoup
import pandas as pd

import app as flask_app
from webscraping_exito import (
    a_numero,
    calcular_resumen,
    desde_json_ld,
    desde_vtex_api,
    limpiar_datos,
)


def test_a_numero_formatos():
    assert a_numero("1.299.900") == 1299900.0
    assert a_numero(89900.0) == 89900.0
    assert a_numero("$ 450.000") == 450000.0
    assert a_numero(None) is None


def test_desde_json_ld():
    html = """
    <html><head>
    <script type="application/ld+json">
    {
      "@type": "Product",
      "sku": "1001",
      "name": "Televisor 55 UHD",
      "brand": {"name": "SAMSUNG"},
      "offers": {
        "price": "1999900",
        "highPrice": "2499900",
        "url": "https://exito.com/tv"
      }
    }
    </script>
    </head></html>
    """
    soup = BeautifulSoup(html, "html.parser")
    filas = desde_json_ld(soup, "televisores", 1)
    assert len(filas) == 1
    assert filas[0]["Marca"] == "SAMSUNG"
    assert filas[0]["Precio_COP"] == 1999900.0


def test_desde_vtex_api():
    muestra = [
        {
            "productReference": "AUD-99",
            "productName": "Audífonos Bluetooth",
            "brand": "SONY",
            "link": "https://exito.com/audifonos",
            "items": [
                {
                    "sellers": [
                        {
                            "commertialOffer": {
                                "Price": 150000,
                                "ListPrice": 200000,
                            }
                        }
                    ]
                }
            ],
        }
    ]
    filas = desde_vtex_api(muestra, "audifonos", 1)
    assert len(filas) == 1
    assert filas[0]["Precio_COP"] == 150000.0
    assert filas[0]["Precio_lista_COP"] == 200000.0


def test_limpiar_datos_y_descuento():
    crudos = [
        {
            "Categoria": "audifonos",
            "SKU": "1",
            "Titulo": "Audífonos A",
            "Marca": "SONY",
            "Precio_COP": 100000,
            "Precio_lista_COP": 200000,
            "Enlace": "https://exito.com/1",
            "Pagina": 1,
        },
        {
            "Categoria": "audifonos",
            "SKU": "1",
            "Titulo": "Audífonos A",
            "Marca": "SONY",
            "Precio_COP": 100000,
            "Precio_lista_COP": 200000,
            "Enlace": "https://exito.com/1",
            "Pagina": 1,
        },
        {
            "Categoria": "audifonos",
            "SKU": "2",
            "Titulo": "Producto inválido",
            "Marca": "X",
            "Precio_COP": 0,
            "Precio_lista_COP": 0,
            "Enlace": "https://exito.com/2",
            "Pagina": 1,
        },
    ]
    df = limpiar_datos(crudos)
    assert len(df) == 1
    assert df.loc[0, "Descuento_%"] == 50.0

    resumen = calcular_resumen(df)
    assert resumen.loc["audifonos", "Cantidad"] == 1
    assert resumen.loc["audifonos", "Promedio"] == 100000.0


def test_ruta_principal_flask(tmp_path, monkeypatch):
    csv_prueba = tmp_path / "productos_test.csv"
    df = pd.DataFrame(
        [
            {
                "Categoria": "televisores",
                "SKU": "TV1",
                "Titulo": "TV Prueba",
                "Marca": "LG",
                "Precio_COP": 1500000.0,
                "Precio_lista_COP": 1800000.0,
                "Enlace": "https://exito.com/tv",
                "Pagina": 1,
                "Descuento_%": 16.7,
            }
        ]
    )
    df.to_csv(csv_prueba, index=False, encoding="utf-8-sig", sep=";")
    monkeypatch.setattr(flask_app, "DATA_PATH", csv_prueba)

    cliente = flask_app.app.test_client()
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert b"TV Prueba" in respuesta.data
