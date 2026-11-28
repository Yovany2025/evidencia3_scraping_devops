# -*- coding: utf-8 -*-
"""Aplicación web Flask para visualizar precios de Almacenes Éxito."""

import os
from pathlib import Path
import pandas as pd
from flask import Flask, redirect, render_template, request, url_for

from webscraping_exito import (
    calcular_resumen,
    extraer_productos,
    guardar_csv,
    limpiar_datos,
)

app = Flask(__name__)
DATA_PATH = Path("data/productos_exito.csv")


def cargar_datos():
    """Carga el CSV existente o ejecuta una extracción inicial."""
    if DATA_PATH.exists():
        return pd.read_csv(DATA_PATH, sep=";", encoding="utf-8-sig")
    crudos = extraer_productos()
    df = limpiar_datos(crudos)
    if not df.empty:
        guardar_csv(df, DATA_PATH)
    return df


@app.route("/")
def index():
    df = cargar_datos()
    categoria = request.args.get("categoria", "todas")
    mensaje = request.args.get("msg", "")

    if df.empty:
        return render_template(
            "index.html",
            productos=[],
            resumen={},
            total=0,
            categoria=categoria,
            mensaje=mensaje or "No hay datos cargados aún.",
        )

    resumen_df = calcular_resumen(df)
    resumen = resumen_df.to_dict(orient="index")

    df_filtrado = (
        df if categoria == "todas" else df[df["Categoria"] == categoria]
    )
    productos = df_filtrado.to_dict(orient="records")

    return render_template(
        "index.html",
        productos=productos,
        resumen=resumen,
        total=len(df_filtrado),
        categoria=categoria,
        mensaje=mensaje,
    )


@app.route("/actualizar", methods=["POST"])
def actualizar():
    crudos = extraer_productos()
    df = limpiar_datos(crudos)
    if not df.empty:
        guardar_csv(df, DATA_PATH)
        msg = f"Datos actualizados en vivo desde VTEX ({len(df)} productos)."
    else:
        msg = "No se obtuvieron datos nuevos; se mantiene el respaldo local."
    return redirect(url_for("index", msg=msg))


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=puerto, debug=True)
