# app.py
"""
Aplicación principal que unifica el flujo de:
- Persona A (core_agent.py) → Genera el SQL desde lenguaje natural con Ollama
- Persona B (server.py - MCP) → Ejecuta la consulta sobre la base de datos
- Persona C (charts.py) → Postprocesa el JSON y genera gráficos

Flujo:
1. Usuario escribe una pregunta en lenguaje natural
2. Se traduce a SQL (CoreAgent)
3. El SQL se envía al MCP (FastAPI) → devuelve JSON con resultados
4. Se transforma a DataFrame
5. Se genera un gráfico:
   - Si hay >= 2 columnas: gráfico normal x vs y
   - Si hay 1 sola columna: conteo de frecuencias
6. Se guarda la imagen PNG en grafico_consultas/
"""

import requests
import pandas as pd
import matplotlib.pyplot as plt
import os
from src.agent.core_agent import CoreAgent


# ============================
# Función para graficar flexible
# ============================
def generar_grafico(df: pd.DataFrame, question: str) -> str:
    """
    Genera un gráfico según las columnas disponibles en el DataFrame.
    - Si hay >= 2 columnas → usa la primera como eje X y la segunda como eje Y.
    - Si hay 1 columna → cuenta las frecuencias y grafica.
    """
    if df.empty:
        return "❌ No hay datos para graficar."

    plt.figure(figsize=(8, 5))  # tamaño del gráfico

    if df.shape[1] >= 2:
        # Caso normal: categoría vs valor numérico
        x_col = df.columns[0]
        y_col = df.columns[1]
        plt.bar(df[x_col], df[y_col])
        plt.xlabel(x_col.capitalize())
        plt.ylabel(y_col.capitalize())
        plt.title(f"{question} (x={x_col}, y={y_col})")

    else:
        # Caso especial: solo 1 columna → graficamos frecuencia de valores
        x_col = df.columns[0]
        freq = df[x_col].value_counts()
        plt.bar(freq.index, freq.values)
        plt.xlabel(x_col.capitalize())
        plt.ylabel("Frecuencia")
        plt.title(f"{question} (conteo de {x_col})")

    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()

    # Guardar imagen con nombre único
    os.makedirs("grafico_consultas", exist_ok=True)
    filename = f"grafico_consultas/grafico_{abs(hash(question))}.png"
    plt.savefig(filename)
    plt.close()

    return f"✅ Gráfico guardado en: {filename}"


# ============================
# Función principal
# ============================
def main():
    # 1. Preguntar en lenguaje natural
    pregunta = input("💬 Escribe tu pregunta en lenguaje natural: ")

    # 2. Inicializar CoreAgent (usa Ollama)
    agent = CoreAgent(db_path="data/ventas.db")

    # 3. Generar SQL desde la pregunta
    sql_query = agent.nl_to_sql(pregunta)
    print("\n✅ SQL generado:")
    print(sql_query)

    # 4. Enviar al MCP (servidor FastAPI en localhost:3000)
    response = requests.post(
        "http://localhost:3000/sql_query",
        json={"query": sql_query}
    )
    data = response.json()

    # 5. Mostrar resultados JSON crudos
    print("\n📊 Resultados JSON recibidos del MCP:")
    print(data)

    # 6. Convertir a DataFrame
    df = pd.DataFrame(data.get("results", []))
    print("\n📋 Vista previa DataFrame:")
    print(df.head())

    # 7. Generar gráfico
    resultado = generar_grafico(df, pregunta)
    print("\n" + resultado)


# ============================
# Punto de entrada
# ============================
if __name__ == "__main__":
    main()
