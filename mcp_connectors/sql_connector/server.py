"""
Conector MCP en FastAPI para exponer consultas SQL sobre la base de datos ventas.db.
El objetivo es que un agente pueda interactuar con la base sin conectarse directamente,
sino a través de este "puente".
"""

# ===========================
# Fix para imports (IMPORTANTE)
# ===========================
# Cuando se ejecuta este archivo directamente, Python no sabe que forma parte
# del paquete. Con esto añadimos la carpeta raíz del proyecto al sys.path
# para que podamos importar de "src".
import sys
import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.append(ROOT_DIR)

# Ahora ya funciona este import
from src.postprocess.charts import process_json_and_generate_chart

# ===========================
# Importamos librerías necesarias
# ===========================
import sqlite3       # Librería estándar de Python para SQLite
from fastapi import FastAPI     # Framework web para crear el servidor
from pydantic import BaseModel  # Para validar los datos de entrada (query SQL)
import uvicorn       # Para correr el servidor FastAPI

# ===========================
# Configuración inicial
# ===========================

# Ruta donde está guardada la base de datos
DB_PATH = os.path.join("data", "ventas.db")

# Creamos la aplicación FastAPI
app = FastAPI(
    title="SQL MCP Connector",  # Nombre del servicio
    version="1.0"               # Versión
)

# ===========================
# Definimos el esquema de entrada
# ===========================
# Esto sirve para que FastAPI sepa qué datos esperamos en la petición POST.
# En este caso, un JSON con una cadena de texto llamada "query".

class SQLQuery(BaseModel):
    query: str   # El SQL que el agente o usuario envía

# ===========================
# Endpoint principal MCP
# ===========================
@app.post("/sql_query")
def run_sql(query: SQLQuery):
    """
    Ejecuta la consulta SQL que viene en el JSON y devuelve los resultados.
    """
    if not os.path.exists(DB_PATH):
        return {"error": f"No se encontró la base de datos en {DB_PATH}"}

    try:
        # 1. Conexión a la base de datos
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row  # Para devolver resultados como diccionario
        cursor = conn.cursor()

        # 2. Ejecutamos el query enviado en el JSON
        cursor.execute(query.query)

        # 3. Obtenemos todas las filas del resultado
        rows = cursor.fetchall()
        results = [dict(row) for row in rows]

        return {"results": results}

    except Exception as e:
        # Si hubo error en ejecución
        return {"error": str(e)}

    finally:
        # Muy importante: cerrar la conexión
        conn.close()

# ===========================
# Endpoint para postprocesar y generar gráficos
# ===========================
@app.post("/postprocess")
def postprocess(json_data: dict):
    """
    Recibe un JSON con los resultados y genera un gráfico en PNG.
    """
    result = process_json_and_generate_chart(json_data)
    return result

# ===========================
# Punto de entrada
# ===========================
if __name__ == "__main__":
    # Levantamos el servidor en el puerto 3000
    uvicorn.run("mcp_connectors.sql_connector.server:app", host="0.0.0.0", port=3000, reload=True)
