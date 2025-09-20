# src/postprocess/charts.py

import pandas as pd
import matplotlib.pyplot as plt
import io
import base64

def generate_dataframe_from_json(json_data: dict) -> pd.DataFrame:
    """
    Convierte JSON (como el que devuelve MCP) a DataFrame.
    """
    results = json_data.get("results", [])
    if not results:
        return pd.DataFrame()
    return pd.DataFrame(results)


def plot_bar(df: pd.DataFrame, x_col: str, y_col: str, title: str) -> str:
    """
    Genera un gráfico de barras y lo retorna como string Base64 (para enviar por API).
    """
    plt.figure(figsize=(8,5))
    plt.bar(df[x_col], df[y_col])
    plt.title(title)
    plt.xlabel(x_col.capitalize())
    plt.ylabel(y_col.capitalize())
    plt.grid(axis="y", linestyle="--", alpha=0.7)

    # Guardar en memoria en lugar de archivo
    buf = io.BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight")
    plt.close()
    buf.seek(0)

    # Convertir a base64 para que pueda viajar por JSON
    img_base64 = base64.b64encode(buf.read()).decode("utf-8")
    return img_base64


def process_json_and_generate_chart(json_data: dict) -> dict:
    """
    Procesa JSON del MCP → DataFrame → gráfico → retorna datos y gráfico en base64.
    """
    df = generate_dataframe_from_json(json_data)
    if df.empty:
        return {"error": "No hay datos para graficar"}

    if df.shape[1] < 2:
        return {"error": "No hay suficientes columnas para generar gráfico"}

    x_col = df.columns[0]
    y_col = df.columns[1]
    img_base64 = plot_bar(df, x_col, y_col, f"{y_col.capitalize()} por {x_col.capitalize()}")

    return {
        "dataframe": df.to_dict(orient="records"),
        "chart_base64": img_base64
    }
