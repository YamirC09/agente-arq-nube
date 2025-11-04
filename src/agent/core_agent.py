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
        """Ejecuta una consulta SQL con soporte para comparaciones sin acentos."""

        import unicodedata

        # Definir función que elimina tildes y acentos
        def unaccent(text):
            if text is None:
                return None
            text = str(text)
            return ''.join(
                c for c in unicodedata.normalize('NFD', text)
                if unicodedata.category(c) != 'Mn'
            )

        # Abrir conexión y registrar función antes de ejecutar el SQL
        with sqlite3.connect(self.db_path) as conn:
            conn.create_function("unaccent", 1, unaccent)  # <-- Registro aquí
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
                "👉 Instrucciones estrictas:\n"
                "- Solo genera una consulta SQL completa y válida.\n"
                "- La consulta debe comenzar con SELECT.\n"
                "- Usa exclusivamente nombres de columnas que existen en el esquema.\n"
                "- No uses DELETE, UPDATE, INSERT, DROP, ALTER ni CREATE.\n"
                "- No incluyas comentarios, explicaciones ni texto adicional.\n\n"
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
        import plotly.express as px
        import os
        import re

        if df.empty:
            return "No hay datos para graficar."

        # Renombrar columnas agregadas para que se vean más limpias
        df = df.rename(columns=lambda c: re.sub(r"sum\((.*?)\)", r"total_\1", c, flags=re.IGNORECASE))
        df = df.rename(columns=lambda c: re.sub(r"avg\((.*?)\)", r"promedio_\1", c, flags=re.IGNORECASE))

        # Detectar columnas numéricas y categóricas
        numeric_cols = [c for c in df.columns if df[c].dtype.kind in "if"]
        categorical_cols = [c for c in df.columns if df[c].dtype.kind not in "if"]

        # Si solo hay id como columna numérica, buscar cantidad o precio
        if numeric_cols == ["id"] or not numeric_cols:
            posibles_y = [col for col in df.columns if col.lower() in ("cantidad", "precio", "total", "total_ventas")]
            if posibles_y:
                numeric_cols = posibles_y
            else:
                # No hay columnas numéricas relevantes
                return "No se encontraron columnas numéricas relevantes para graficar."

        # Elegir mejor eje X (algo más significativo que id)
        posibles_x = [c for c in ["producto", "vendedor", "sede", "fecha"] if c in df.columns]
        if posibles_x:
            x_col = posibles_x[0]
        elif categorical_cols:
            x_col = categorical_cols[0]
        else:
            x_col = "id"

        y_col = numeric_cols[0]

        # Si hay filas repetidas, agrupar automáticamente
        if len(df) > 1 and x_col in df.columns and y_col in df.columns:
            df = df.groupby(x_col, as_index=False)[y_col].sum()

        # Crear gráfico
        fig = px.bar(
            df,
            x=x_col,
            y=y_col,
            text_auto=True,
            title=question.capitalize(),
            labels={x_col: x_col.capitalize(), y_col: y_col.capitalize()},
        )

        # Guardar gráfico
        path = f"output/graph_{abs(hash(question))}.html"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fig.update_traces(textposition="outside")
        fig.update_layout(showlegend=False)
        fig.write_html(path)

        return f"📊 Gráfico generado en {path}"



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

