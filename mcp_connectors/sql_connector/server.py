from src.postprocess.charts import process_json_and_generate_chart
"""
Conector MCP en FastAPI para exponer consultas SQL sobre la base de datos ventas.db.
El objetivo es que un agente pueda interactuar con la base sin conectarse directamente,
sino a través de este "puente".
"""

# ===========================
# Importamos librerías necesarias
# ===========================
import sqlite3       # Librería estándar de Python para SQLite
import os            # Para manejar rutas de archivos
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
# Definimos un endpoint POST en /sql_query
# Este será el "tool MCP" al que el agente va a llamar.

@app.post("/sql_query")
def run_sql(query: SQLQuery):
    """
    Ejecuta la consulta SQL que viene en el JSON y devuelve los resultados.
    """
    
    # 1. Verificamos que el archivo de la base de datos exista
    if not os.path.exists(DB_PATH):
        return {"error": f"No se encontró la base de datos en {DB_PATH}"}

    try:
        # 2. Abrimos conexión a la base de datos
        conn = sqlite3.connect(DB_PATH)

        # 3. Configuramos row_factory para que los resultados se devuelvan como diccionarios
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # 4. Ejecutamos el query enviado en el JSON
        cursor.execute(query.query)

        # 5. Obtenemos todas las filas del resultado
        rows = cursor.fetchall()

        # 6. Convertimos cada fila a diccionario (columna: valor)
        results = [dict(row) for row in rows]

        # 7. Retornamos el resultado como JSON
        return {"results": results}

    except Exception as e:
        # Si hubo un error en la ejecución del query, lo devolvemos
        return {"error": str(e)}

    finally:
        # Cerramos la conexión (muy importante)
        conn.close()

#Endpoint para postprocesar y generar gráficos
@app.post("/postprocess")
def postprocess(json_data: dict):
    result = process_json_and_generate_chart(json_data)
    return result

# ===========================
# Punto de entrada
# ===========================
# Esta parte se ejecuta solo si corres el archivo directamente:
#   python mcp_connectors/sql_connector/server.py

if __name__ == "__main__":
    # Levantamos el servidor en el puerto 3000 (puerto típico para MCP)
    uvicorn.run("server:app", host="0.0.0.0", port=3000, reload=True)
