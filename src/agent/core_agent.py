# src/agent/core_agent.py
import sqlite3
import pandas as pd
import os
import re
import logging
from langchain_community.llms import Ollama

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ----- PromptTemplate casero compatible con LangChain 1.0.3 -----
class PromptTemplate:
    def __init__(self, template: str, input_variables: list):
        self.template = template
        self.input_variables = input_variables

    def format(self, **kwargs):
        return self.template.format(**kwargs)


# ----- Conexión y consultas SQLite -----
class SQLConnector:
    """Manejador de conexión SQLite."""

    def __init__(self, db_path="data/ventas.db"):
        self.db_path = db_path

    def execute_query(self, query: str) -> pd.DataFrame:
        import unicodedata

        def unaccent(text):
            if text is None:
                return None
            text = str(text)
            return ''.join(
                c for c in unicodedata.normalize("NFD", text)
                if unicodedata.category(c) != "Mn"
            )

        with sqlite3.connect(self.db_path) as conn:
            conn.create_function("unaccent", 1, unaccent)
            df = pd.read_sql_query(query, conn)
        return df

    def get_table_columns(self, table_name: str = "ventas") -> list:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({table_name});")
            rows = cursor.fetchall()
        return [r[1] for r in rows]


# ----- Core Agent -----
class CoreAgent:
    def __init__(self, db_path="data/ventas.db"):
        # LLM Ollama
        self.llm = Ollama(model="mistral", temperature=0)

        self.prompt = PromptTemplate(
        input_variables=["question", "schema"],
        template=(
            "Eres un asistente SQL experto en SQLite. "
            "Responde ÚNICAMENTE con UNA consulta SQL válida para la tabla 'ventas'. "
            "No agregues texto adicional ni explicaciones.\n\n"
            "👉 Instrucciones estrictas:\n"
            "- Solo genera una consulta SQL completa y válida.\n"
            "- La consulta debe comenzar con SELECT.\n"
            "- Usa exclusivamente nombres de columnas que existen en el esquema.\n"
            "- No uses DELETE, UPDATE, INSERT, DROP, ALTER ni CREATE.\n"
            "- No incluyas comentarios, explicaciones ni texto adicional.\n"
            "- IMPORTANTE: Usa SOLO sintaxis de SQLite.\n\n"
            "📅 Funciones de fecha en SQLite (OBLIGATORIO):\n"
            "- Para extraer año: strftime('%Y', fecha)\n"
            "- Para extraer mes: strftime('%m', fecha)\n"
            "- Para agrupar por año: GROUP BY strftime('%Y', fecha)\n"
            "- Para agrupar por mes: GROUP BY strftime('%m', fecha)\n"
            "- NUNCA uses: YEAR(), MONTH(), DAY(), EXTRACT()\n\n"
            "⚠️ IMPORTANTE - Cuando pregunten por 'ventas':\n"
            "- 'Ventas totales' o 'ingresos' = SUM(cantidad * precio)\n"
            "- 'Cantidad vendida' o 'unidades' = SUM(cantidad)\n"
            "- 'Número de transacciones' = COUNT(*)\n"
            "- Por defecto, 'ventas' se refiere a ingresos: SUM(cantidad * precio)\n"
            "- NUNCA uses COUNT(*) para calcular ventas, usa SUM()\n\n"
            "💡 Ejemplo correcto:\n"
            "- Mes con más ventas: SELECT strftime('%m', fecha) as mes, SUM(cantidad*precio) as total_ventas FROM ventas GROUP BY strftime('%m', fecha) ORDER BY total_ventas DESC LIMIT 1\n\n"
            "Esquema de la tabla ventas: {schema}\n\n"
            "Pregunta: {question}\n\n"
            "SQL:"
        )
    )

        self.sql_connector = SQLConnector(db_path)

    # ----- Extracción y sanitizado SQL -----
    def _extract_first_select(self, text: str) -> str:
        if not text:
            return ""
        m = re.search(r"(select\b.*?;)", text, flags=re.IGNORECASE | re.DOTALL)
        if m:
            return m.group(1).strip()
        for line in text.strip().splitlines():
            if line.strip().lower().startswith("select"):
                return line.strip()
        return text.strip()

    def _sanitize_sql(self, sql: str) -> str:
        sql = self._extract_first_select(sql)
        sql_lower = sql.lower()
        if not sql_lower.startswith("select"):
            raise ValueError("Solo se permiten consultas SELECT.")
        forbidden = ["drop", "delete", "update", "insert", "alter", "create"]
        if any(word in sql_lower for word in forbidden):
            raise ValueError("Consulta SQL contiene comandos no permitidos.")
        if ";" in sql:
            sql = sql.split(";")[0].strip() + ";"
        if "limit" not in sql_lower:
            sql = sql[:-1] + " LIMIT 100;" if sql.endswith(";") else sql + " LIMIT 100"
        return sql

    # ----- NL → SQL sin LLMChain -----
    def nl_to_sql(self, question: str) -> str:
        cols = self.sql_connector.get_table_columns("ventas")
        schema = ", ".join(cols)
        prompt_text = self.prompt.format(question=question, schema=schema)

        # ✔️ Generar texto usando Ollama correctamente
        response = self.llm.generate([prompt_text])
        raw = response.generations[0][0].text

        sql_query = self._sanitize_sql(raw)
        return sql_query



    # ----- Ejecutar SQL -----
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

    # ----- Generación de gráficos -----
    def generate_plot(self, df: pd.DataFrame, question: str) -> str:
        import plotly.express as px

        if df.empty:
            return "No hay datos para graficar."

        df = df.rename(columns=lambda c: re.sub(r"sum\((.*?)\)", r"total_\1", c, flags=re.IGNORECASE))
        df = df.rename(columns=lambda c: re.sub(r"avg\((.*?)\)", r"promedio_\1", c, flags=re.IGNORECASE))

        numeric_cols = [c for c in df.columns if df[c].dtype.kind in "if"]
        categorical_cols = [c for c in df.columns if df[c].dtype.kind not in "if"]

        if numeric_cols == ["id"] or not numeric_cols:
            posibles_y = [col for col in df.columns if col.lower() in ("cantidad", "precio", "total", "total_ventas")]
            numeric_cols = posibles_y if posibles_y else numeric_cols

        posibles_x = [c for c in ["producto", "vendedor", "sede", "fecha"] if c in df.columns]
        x_col = posibles_x[0] if posibles_x else (categorical_cols[0] if categorical_cols else "id")
        y_col = numeric_cols[0] if numeric_cols else "id"

        if len(df) > 1 and x_col in df.columns and y_col in df.columns:
            df = df.groupby(x_col, as_index=False)[y_col].sum()

        fig = px.bar(
            df,
            x=x_col,
            y=y_col,
            text_auto=True,
            title=question.capitalize(),
            labels={x_col: x_col.capitalize(), y_col: y_col.capitalize()},
        )

        path = f"output/graph_{abs(hash(question))}.html"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fig.update_traces(textposition="outside")
        fig.update_layout(showlegend=False)
        fig.write_html(path)

        return f"📊 Gráfico generado en {path}"

    # ----- Guardar CSV -----
    def save_file(self, df: pd.DataFrame, filename="output/data.csv") -> str:
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        df.to_csv(filename, index=False)
        return f"Archivo guardado en {filename}"

    # ----- Manejo principal de preguntas -----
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
