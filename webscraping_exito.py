# -*- coding: utf-8 -*-
"""Módulo de Web Scraping y limpieza de datos para Almacenes Éxito (VTEX)."""

import json
import re
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "es-CO,es;q=0.9",
}

BUSQUEDAS_DEFAULT = {
    "televisores": "televisor",
    "audifonos": "audifonos",
}


def a_numero(valor):
    """Convierte '1.299.900', 1299900.0 o '1299900' en el número 1299900.0."""
    if valor is None or isinstance(valor, bool):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)

    texto = str(valor).strip()
    if re.fullmatch(r"[\d.]+", texto) and texto.count(".") == 1:
        limpio = re.sub(r"[^\d.]", "", texto)
    else:
        limpio = re.sub(r"[^\d]", "", texto)
    return float(limpio) if limpio else None


def buscar_productos_json(nodo, encontrados):
    """Recorre un JSON-LD (listas, @graph, itemListElement) y extrae Product."""
    if isinstance(nodo, list):
        for item in nodo:
            buscar_productos_json(item, encontrados)
    elif isinstance(nodo, dict):
        if nodo.get("@type") == "Product":
            encontrados.append(nodo)
        for clave in ("@graph", "itemListElement", "item"):
            if clave in nodo:
                buscar_productos_json(nodo[clave], encontrados)


def desde_json_ld(soup, categoria, pagina):
    """Método 1: extracción desde datos estructurados JSON-LD."""
    filas = []
    for script in soup.find_all("script", type="application/ld+json"):
        if not script.string:
            continue
        try:
            datos = json.loads(script.string)
        except Exception:
            continue

        items = []
        buscar_productos_json(datos, items)
        for p in items:
            oferta = p.get("offers", {})
            if isinstance(oferta, list):
                oferta = oferta[0] if oferta else {}
            marca = p.get("brand", {})
            marca = marca.get("name") if isinstance(marca, dict) else marca
            filas.append({
                "Categoria": categoria,
                "SKU": p.get("sku") or p.get("productID"),
                "Titulo": p.get("name"),
                "Marca": marca or "No disponible",
                "Precio_COP": a_numero(
                    oferta.get("price") or oferta.get("lowPrice")
                ),
                "Precio_lista_COP": a_numero(oferta.get("highPrice")),
                "Enlace": oferta.get("url") or p.get("url"),
                "Pagina": pagina,
            })
    return filas


def desde_vtex_api(lista_json, categoria, pagina):
    """Método 2 (respaldo): respuesta JSON de la API pública de VTEX."""
    filas = []
    for p in lista_json:
        try:
            oferta = p["items"][0]["sellers"][0]["commertialOffer"]
        except Exception:
            oferta = {}
        filas.append({
            "Categoria": categoria,
            "SKU": p.get("productReference") or p.get("productId"),
            "Titulo": p.get("productName"),
            "Marca": p.get("brand") or "No disponible",
            "Precio_COP": a_numero(oferta.get("Price")),
            "Precio_lista_COP": a_numero(oferta.get("ListPrice")),
            "Enlace": p.get("link"),
            "Pagina": pagina,
        })
    return filas


def extraer_productos(
    busquedas=None,
    paginas=3,
    por_pagina=24,
    pausa=2.0,
    timeout=20,
):
    """Ejecuta la extracción paginada en Éxito con respaldo en API VTEX."""
    busquedas = busquedas or BUSQUEDAS_DEFAULT
    todos_los_productos = []

    for categoria, termino in busquedas.items():
        for pagina in range(paginas):
            encontrados = []
            try:
                url_html = (
                    f"https://www.exito.com/s?q={termino}"
                    f"&sort=score_desc&page={pagina}"
                )
                r = requests.get(url_html, headers=HEADERS, timeout=timeout)
                if r.status_code == 200:
                    soup_pag = BeautifulSoup(r.content, "html.parser")
                    encontrados = desde_json_ld(soup_pag, categoria, pagina + 1)

                if not encontrados:
                    inicio = pagina * por_pagina
                    fin = inicio + por_pagina - 1
                    url_api = (
                        "https://www.exito.com/api/catalog_system/pub/"
                        f"products/search?ft={termino}&_from={inicio}&_to={fin}"
                    )
                    r2 = requests.get(url_api, headers=HEADERS, timeout=timeout)
                    if r2.status_code in (200, 206):
                        encontrados = desde_vtex_api(
                            r2.json(), categoria, pagina + 1
                        )

                todos_los_productos.extend(encontrados)
            except requests.RequestException:
                continue

            if pausa > 0:
                time.sleep(pausa)

    return todos_los_productos


def limpiar_datos(productos):
    """Limpia precios, elimina duplicados y calcula porcentaje de descuento."""
    columnas = [
        "Categoria",
        "SKU",
        "Titulo",
        "Marca",
        "Precio_COP",
        "Precio_lista_COP",
        "Enlace",
        "Pagina",
        "Descuento_%",
    ]
    if not productos:
        return pd.DataFrame(columns=columnas)

    df = pd.DataFrame(productos)
    df["Precio_COP"] = pd.to_numeric(df["Precio_COP"], errors="coerce")
    df["Precio_lista_COP"] = pd.to_numeric(
        df["Precio_lista_COP"], errors="coerce"
    )
    df = (
        df.dropna(subset=["Titulo", "Precio_COP"])
        .query("Precio_COP > 0")
        .drop_duplicates(subset=["Categoria", "Titulo"])
        .reset_index(drop=True)
    )
    df["Descuento_%"] = (
        (df["Precio_lista_COP"] - df["Precio_COP"])
        / df["Precio_lista_COP"]
        * 100
    ).where(df["Precio_lista_COP"] > df["Precio_COP"], 0).round(1)

    return df


def calcular_resumen(df):
    """Genera estadísticas descriptivas por categoría."""
    if df.empty:
        return pd.DataFrame()
    resumen = (
        df.groupby("Categoria")
        .agg(
            Cantidad=("Precio_COP", "count"),
            Promedio=("Precio_COP", "mean"),
            Mediana=("Precio_COP", "median"),
            Minimo=("Precio_COP", "min"),
            Maximo=("Precio_COP", "max"),
            Descuento_Promedio=("Descuento_%", "mean"),
        )
        .round({
            "Promedio": 0,
            "Mediana": 0,
            "Minimo": 0,
            "Maximo": 0,
            "Descuento_Promedio": 1,
        })
    )
    return resumen


def guardar_csv(df, ruta="data/productos_exito.csv"):
    """Guarda el DataFrame limpio en formato CSV separado por punto y coma."""
    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(destino, index=False, encoding="utf-8-sig", sep=";")
    return destino


if __name__ == "__main__":
    print("Iniciando extracción de Almacenes Éxito...")
    crudos = extraer_productos()
    df_limpio = limpiar_datos(crudos)
    print(f"Productos únicos recolectados: {len(df_limpio)}")
    if not df_limpio.empty:
        ruta_guardada = guardar_csv(df_limpio)
        print(f"Archivo guardado en: {ruta_guardada}")
        print("\nResumen por categoría:")
        print(calcular_resumen(df_limpio))
