# src/agent/test_core_agent.py
"""
Script de prueba para el CoreAgent.

Este archivo permite ejecutar preguntas de ejemplo en lenguaje natural
y validar si:
1. El agente traduce correctamente la pregunta → SQL.
2. La consulta se ejecuta contra la base `ventas.db`.
3. Se devuelven resultados, gráficos o archivos según corresponda.
"""

from core_agent import CoreAgent

def run_tests():
    # Inicializamos el agente, que se conecta a la base SQLite y al modelo Ollama.
    agent = CoreAgent(db_path="data/ventas.db")

    # Lista de preguntas de ejemplo (puedes añadir más según tu esquema de la tabla ventas).
    questions = [
        "Muestra las primeras 10 filas de la tabla ventas",     # → debería devolver tabla
        "Genera un gráfico con las ventas por sede",            # → debería generar gráfico
        "Exporta un archivo CSV con las ventas",                # → debería generar archivo CSV
        "Dame el total de ventas por producto"                  # → debería devolver tabla resumida
    ]

    for q in questions:
        print("\n==============================")
        print(f"💬 Pregunta: {q}")
        print("------------------------------")

        # Usamos el método principal del agente
        result = agent.handle_question(q)

        # Mostramos el resultado (puede ser texto, ruta de gráfico, o archivo generado)
        print(f"📌 Respuesta:\n{result}")


if __name__ == "__main__":
    run_tests()
