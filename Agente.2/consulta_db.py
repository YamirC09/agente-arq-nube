import sqlite3

# Conectar a la base de datos
conn = sqlite3.connect('ventas.db')
cursor = conn.cursor()

# Ejecutar una consulta de ejemplo
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tablas = cursor.fetchall()

print("Tablas en la base de datos:")
for tabla in tablas:
    print(tabla[0])

# Cerrar la conexión
conn.close()
