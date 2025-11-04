# app.py
import streamlit as st
import pandas as pd
import plotly.express as px
from src.agent.core_agent import CoreAgent  # ajusta si moviste a core/
from unidecode import unidecode

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(
    page_title="Asistente de Ventas",
    page_icon="📊",
    layout="wide"
)

st.title("🧠 Asistente de Ventas Inteligente")
st.write("Consulta tu base de datos de ventas en lenguaje natural y visualiza los resultados.")

# --- INSTANCIA DEL AGENTE ---
agent = CoreAgent(db_path="data/ventas.db")

# --- INPUT DE CONSULTA ---
consulta = st.text_area(
    "🔍 Escribe tu consulta:",
    placeholder="Ejemplo: Muéstrame las ventas totales por mes en 2024",
    height=100
)

# --- OPCIONES DE VISUALIZACIÓN ---
tipos_grafico = ["Automático", "Barras", "Líneas", "Torta", "Area"]
tipo_grafico = st.selectbox("📈 Tipo de grafico:", tipos_grafico)

# --- BOTÓN EJECUTAR ---
if st.button("🚀 Ejecutar consulta"):
    if not consulta.strip():
        st.warning("Por favor, escribe una consulta antes de continuar.")
    else:
        with st.spinner("Procesando tu consulta..."):
            try:
                # 1️⃣ Generar SQL y ejecutar
                sql = agent.nl_to_sql(consulta)
                sql = sql.lower()
                sql = unidecode(sql)  # Eliminar acentos para consistencia
                st.code(sql, language="sql")

                df = agent.execute_sql(sql)

                # 2️⃣ Mostrar resultados tabulares
                if df.empty:
                    st.info("No se encontraron resultados.")
                else:
                    st.subheader("📋 Resultados")
                    st.dataframe(df)

                    
                    # 3️⃣ Mostrar gráfico según tipo
                    if tipo_grafico != "Automático":
                        fig = None

                        # Detectar columnas relevantes automáticamente
                        numeric_cols = df.select_dtypes(include="number").columns.tolist()
                        text_cols = df.select_dtypes(exclude="number").columns.tolist()

                        # Elegir ejes automáticamente (prioriza nombres significativos)
                        y_col = None
                        x_col = None

                        if "precio" in df.columns:
                            y_col = "precio"
                        elif "cantidad" in df.columns:
                            y_col = "cantidad"
                        elif numeric_cols:
                            y_col = numeric_cols[0]

                        # Eje X
                        for c in ["producto", "sede", "vendedor", "fecha"]:
                            if c in df.columns:
                                x_col = c
                                break
                        if x_col is None and text_cols:
                            x_col = text_cols[0]
                        if x_col is None and len(df.columns) > 1:
                            x_col = df.columns[0]

                        # Si hay valores repetidos en X, agrupar por promedio o suma
                        if x_col and y_col and df[x_col].duplicated().any():
                            df = df.groupby(x_col, as_index=False)[y_col].sum()

                        # Generar gráfico
                        if tipo_grafico == "Barras":
                            fig = px.bar(df, x=x_col, y=y_col, title=f"{tipo_grafico}: {x_col} vs {y_col}")
                        elif tipo_grafico == "Líneas":
                            fig = px.line(df, x=x_col, y=y_col, title=f"{tipo_grafico}: {x_col} vs {y_col}")
                        elif tipo_grafico == "Torta" and x_col and y_col:
                            fig = px.pie(df, names=x_col, values=y_col, title=f"{tipo_grafico}: {x_col}")
                        elif tipo_grafico == "Area":
                            fig = px.area(df, x=x_col, y=y_col, title=f"{tipo_grafico}: {x_col} vs {y_col}")

                        # Mostrar resultado
                        if fig:
                            st.subheader("📊 Visualizacion")
                            st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.warning("No se pudo generar el gráfico para estos datos.")
                    else:
                        st.info("Puedes seleccionar un tipo de gráfico para visualizar los datos.")

            except Exception as e:
                st.error(f"❌ Error: {e}")
