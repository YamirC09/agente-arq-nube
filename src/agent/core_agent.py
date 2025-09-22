''' # src/agent/core_agent.py

import sqlite3
import pandas as pd
import plotly.express as px
from langchain.chains import LLMChain
from langchain_core.prompts import PromptTemplate
from langchain_community.llms import Ollama  # ✅ Reemplazo de OpenAI
import os

class SQLConnector:
    """Conector simple a SQLite para ejecutar consultas SQL y devolver DataFrame."""
    def __init__(self, db_path="ventas.db"):
        self.db_path = db_path

    def execute_query(self, query: str) -> pd.DataFrame:
        # Abrir conexión SQLite y ejecutar consulta dentro de contexto para cierre automático
        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn)
        return df

class CoreAgent:
    def __init__(self, db_path="ventas.db"):
        # ✅ Usamos Ollama con un modelo local como "mistral"
        self.llm = Ollama(model="mistral", temperature=0)

        self.prompt = PromptTemplate(
            input_variables=["question"],
            template=(
                "Eres un asistente que traduce preguntas en lenguaje natural sobre ventas "
                "a consultas SQL seguras para la tabla 'ventas'. Solo genera consultas SELECT.\n"
                "Pregunta: {question}\nSQL:"
            )
        )
        self.chain = LLMChain(llm=self.llm, prompt=self.prompt)
        self.sql_connector = SQLConnector(db_path)

    def nl_to_sql(self, question: str) -> str:
        """
        Traduce la pregunta en lenguaje natural a una consulta SQL usando el LLM.
        Luego sanitiza la consulta para seguridad.
        """
        sql_query = self.chain.run(question=question)
        sql_query = self._sanitize_sql(sql_query)
        return sql_query

    def _sanitize_sql(self, sql: str) -> str:
        """
        Valida que la consulta SQL sea segura:
        - Solo permite consultas SELECT.
        - No permite comandos peligrosos (DROP, DELETE, UPDATE, INSERT, ALTER).
        - Agrega LIMIT 1000 si no está presente para limitar resultados.
        """
        sql_lower = sql.strip().lower()
        if not sql_lower.startswith("select"):
            raise ValueError("Solo se permiten consultas SELECT.")
        forbidden = ["drop", "delete", "update", "insert", "alter"]
        if any(word in sql_lower for word in forbidden):
            raise ValueError("Consulta SQL contiene comandos no permitidos.")
        if "limit" not in sql_lower:
            sql += " LIMIT 100"
        return sql

    def execute_sql(self, sql: str) -> pd.DataFrame:
        """Ejecuta la consulta SQL usando el conector y devuelve un DataFrame."""
        return self.sql_connector.execute_query(sql)

    def generate_plot(self, df: pd.DataFrame, question: str) -> str:
        """
        Genera un gráfico de barras sencillo:
        - Busca la primera columna como eje X.
        - Busca la primera columna numérica como eje Y.
        - Guarda el gráfico como archivo HTML con nombre único.
        """
        if df.empty:
            return "No hay datos para graficar."

        numeric_cols = df.select_dtypes(include='number').columns
        if len(numeric_cols) == 0:
            return "No hay columnas numéricas para graficar."

        x_col = df.columns[0]
        y_col = numeric_cols[0]

        fig = px.bar(df, x=x_col, y=y_col, title=question)
        graph_path = f"output/graph_{abs(hash(question))}.html"
        os.makedirs(os.path.dirname(graph_path), exist_ok=True)
        fig.write_html(graph_path)
        return f"Gráfico generado y guardado en {graph_path}"

    def save_file(self, df: pd.DataFrame, filename="output/data.csv") -> str:
        """Guarda el DataFrame en un archivo CSV."""
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        df.to_csv(filename, index=False)
        return f"Archivo guardado en {filename}"

    def handle_question(self, question: str):
        """
        Flujo principal para manejar preguntas:
        - Traduce NL a SQL.
        - Ejecuta consulta.
        - Decide si genera gráfico, guarda archivo o devuelve tabla según keywords.
        """
        try:
            sql = self.nl_to_sql(question)
            df = self.execute_sql(sql)

            question_lower = question.lower()
            if any(keyword in question_lower for keyword in ["gráfico", "grafico", "gráficos", "grafica"]):
                return self.generate_plot(df, question)
            elif any(keyword in question_lower for keyword in ["archivo", "csv", "excel"]):
                filename = "output/ventas.csv"
                return self.save_file(df, filename)
            else:
                if df.empty:
                    return "No se encontraron resultados."
                return df.head(10).to_string(index=False)
        except Exception as e:
            return f"Error: {e}"

            '''

# src/agent/core_agent.py
import sqlite3
import pandas as pd
import plotly.express as px
import os
import re
import logging

# Versión actual: si aún usas langchain-ollama no instalado, mantén estas imports.
# Más adelante puedes migrar a langchain-ollama para quitar warnings.
from langchain.chains import LLMChain
from langchain_core.prompts import PromptTemplate
from langchain_community.llms import Ollama

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SQLConnector:
    """Manejador de conexión SQLite."""

    def __init__(self, db_path="data/ventas.db"):
        self.db_path = db_path

    def execute_query(self, query: str) -> pd.DataFrame:
        with sqlite3.connect(self.db_path) as conn:
            df = pd.read_sql_query(query, conn)
        return df

    def get_table_columns(self, table_name: str = "ventas") -> list:
        """Devuelve lista de columnas de una tabla."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({table_name});")
            rows = cursor.fetchall()
        return [r[1] for r in rows]  # segunda columna = nombre de columna


class CoreAgent:
    def __init__(self, db_path="data/ventas.db"):
        # LLM usando Ollama local
        self.llm = Ollama(model="mistral", temperature=0)

        # Prompt que obliga a devolver SOLO SQL
        self.prompt = PromptTemplate(
            input_variables=["question", "schema"],
            template=(
                "Eres un asistente SQL. "
                "Responde ÚNICAMENTE con UNA consulta SQL válida para la tabla 'ventas'. "
                "No agregues texto adicional ni explicaciones.\n\n"
                "Esquema de la tabla ventas: {schema}\n\n"
                "Pregunta: {question}\n\n"
                "SQL:"
            ),
        )

        self.chain = LLMChain(llm=self.llm, prompt=self.prompt)
        self.sql_connector = SQLConnector(db_path)

    # --------- EXTRACCIÓN DE SQL ---------
    def _extract_first_select(self, text: str) -> str:
        """Extrae la primera sentencia SELECT ... ; de la respuesta."""
        if not text:
            return ""
        m = re.search(r"(select\b.*?;)", text, flags=re.IGNORECASE | re.DOTALL)
        if m:
            return m.group(1).strip()

        # fallback: primera línea que empiece con SELECT
        for line in text.strip().splitlines():
            if line.strip().lower().startswith("select"):
                return line.strip()
        return text.strip()

    def _sanitize_sql(self, sql: str) -> str:
        """Valida y limpia SQL generado por el LLM."""
        sql = self._extract_first_select(sql)
        sql_lower = sql.lower()

        if not sql_lower.startswith("select"):
            raise ValueError("Solo se permiten consultas SELECT.")

        # Bloquea instrucciones peligrosas
        forbidden = ["drop", "delete", "update", "insert", "alter", "create"]
        if any(word in sql_lower for word in forbidden):
            raise ValueError("Consulta SQL contiene comandos no permitidos.")

        # Dejar solo la primera sentencia si hay varias
        if ";" in sql:
            sql = sql.split(";")[0].strip() + ";"

        # Agregar LIMIT si no existe
        if "limit" not in sql_lower:
            if sql.endswith(";"):
                sql = sql[:-1] + " LIMIT 100;"
            else:
                sql += " LIMIT 100"
        return sql

    # --------- NL → SQL ---------
    def nl_to_sql(self, question: str) -> str:
        cols = self.sql_connector.get_table_columns("ventas")
        schema = ", ".join(cols)

        raw = self.chain.run(question=question, schema=schema)
        sql_query = self._sanitize_sql(raw)
        return sql_query

    # --------- EJECUTAR SQL ---------
    def execute_sql(self, sql: str) -> pd.DataFrame:
        try:
            return self.sql_connector.execute_query(sql)
        except sqlite3.OperationalError as e:
            msg = str(e)
            m = re.search(r"no such column: ([\w_]+)", msg, flags=re.IGNORECASE)
            if m:
                missing = m.group(1)
                available = self.sql_connector.get_table_columns("ventas")
                raise RuntimeError(
                    f"La columna '{missing}' no existe. Columnas disponibles: {available}"
                )
            raise

    # --------- SALIDAS ---------
    def generate_plot(self, df: pd.DataFrame, question: str) -> str:
        if df.empty:
            return "No hay datos para graficar."

        numeric_cols = df.select_dtypes(include="number").columns
        if not numeric_cols.any():
            return "No hay columnas numéricas para graficar."

        x_col, y_col = df.columns[0], numeric_cols[0]

        fig = px.bar(df, x=x_col, y=y_col, title=question)
        path = f"output/graph_{abs(hash(question))}.html"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fig.write_html(path)
        return f"Gráfico guardado en {path}"

    def save_file(self, df: pd.DataFrame, filename="output/data.csv") -> str:
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        df.to_csv(filename, index=False)
        return f"Archivo guardado en {filename}"

    # --------- MANEJO PRINCIPAL ---------
    def handle_question(self, question: str):
        try:
            sql = self.nl_to_sql(question)
            logger.info("SQL generado: %s", sql)
            df = self.execute_sql(sql)

            q = question.lower()
            if any(k in q for k in ["gráfico", "grafico", "gráficos", "grafica"]):
                return self.generate_plot(df, question)
            elif any(k in q for k in ["archivo", "csv", "excel"]):
                return self.save_file(df)
            else:
                return "No se encontraron resultados." if df.empty else df.head(10).to_string(index=False)
        except Exception as e:
            logger.exception("Error en handle_question")
            return f"Error: {e}"

