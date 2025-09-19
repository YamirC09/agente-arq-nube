import sqlite3
import pandas as pd
import os

# Rutas de la base de datos y el archivo CSV
DB_PATH = os.path.join("data", "ventas.db")
CSV_PATH = os.path.join("data", "ventas.csv")

def init_db():
    # 1. Verificar que el archivo CSV existe
    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"No se encontró el archivo {CSV_PATH}")

    # 2. Cargar datos desde el CSV en un DataFrame
    df = pd.read_csv(CSV_PATH)

    # 3. Conectar (o crear) la base de datos SQLite
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 4. Crear la tabla "ventas" si no existe
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ventas (
        id INTEGER PRIMARY KEY,
        vendedor TEXT,
        sede TEXT,
        producto TEXT,
        cantidad INTEGER,
        precio REAL,
        fecha TEXT
    );
    """)

    # 5. Revisar cuántos registros hay en la tabla
    cursor.execute("SELECT COUNT(*) FROM ventas;")
    row_count = cursor.fetchone()[0]

    # 6. Si la tabla está vacía, insertar todos los datos del CSV
    if row_count == 0:
        print("La tabla está vacía. Cargando datos desde CSV...")
        # Insertar filas del DataFrame a la tabla SQLite
        df.to_sql("ventas", conn, if_exists="append", index=False)
        print(f"Se insertaron {len(df)} registros en la tabla 'ventas'.")
    else:
        # Si ya hay datos, no hacer nada
        print(f"La tabla 'ventas' ya tiene {row_count} registros. No se insertaron datos.")

    # 7. Guardar cambios y cerrar conexión
    conn.commit()
    conn.close()

# Punto de entrada del script
if __name__ == "__main__":
    init_db()
