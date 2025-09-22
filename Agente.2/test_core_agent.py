from src.agent.core_agent import CoreAgent

def main():
    agent = CoreAgent(db_path="ventas.db")

    preguntas = [
        "Top 5 productos más vendidos en Medellín",
        "Vendedor con más ventas por sede Bogotá",
        "Guarda las ventas por vendedor en un archivo CSV",
        "¿Cuántas unidades se vendieron del Producto A?"
    ]

    for pregunta in preguntas:
        print(f"Pregunta: {pregunta}")
        resultado = agent.handle_question(pregunta)
        print(f"Resultado:\n{resultado}\n{'-'*40}")

if __name__ == "__main__":
    main()


