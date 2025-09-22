# src/postprocess/test_charts.py

import json
import base64
from charts import process_json_and_generate_chart

# ==============================
# 1. Simular JSON como si viniera del MCP (persona B)
# ==============================
json_data = {
    "results": [
        {"producto": "Camiseta", "total_vendido": 120},
        {"producto": "Zapatos", "total_vendido": 90},
        {"producto": "Pantalón", "total_vendido": 75},
        {"producto": "Gorra", "total_vendido": 60}
    ]
}

# ==============================
# 2. Procesar con la persona C (charts.py)
# ==============================
output = process_json_and_generate_chart(json_data)

# ==============================
# 3. Revisar resultados en consola
# ==============================
print("📊 DataFrame en formato JSON:")
print(json.dumps(output["dataframe"], indent=2, ensure_ascii=False))

print("\n🖼️ Imagen en Base64 (primeros 100 caracteres):")
print(output["chart_base64"][:100] + "...")

# ==============================
# 4. Guardar imagen en archivo .png
# ==============================
# Decodificar la cadena Base64 y escribir como archivo
with open("chart_test.png", "wb") as f:
    f.write(base64.b64decode(output["chart_base64"]))

print("\n✅ Gráfico guardado en chart_test.png")
