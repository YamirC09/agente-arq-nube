# 🛒 Agente Inteligente de Ventas con MCP + LangChain

Este proyecto implementa un **agente inteligente** que:
- Recibe preguntas en **lenguaje natural** sobre las ventas.
- Traduce esas preguntas a **consultas SQL** usando LangChain (Persona A).
- Ejecuta las consultas contra una base SQLite expuesta vía un **servidor MCP con FastAPI** (Persona B).
- Devuelve los resultados como tabla, **gráfico** o **archivo CSV/Excel** (Persona C).

---

## 📂 Estructura del proyecto

```
DataBase-Agente-Ventas/
│── data/
│   ├── ventas.csv       # Datos de ejemplo 
│   ├── ventas.db        # Base SQLite con la tabla ventas
│
│── mcp_connectors/
│   └── sql_connector/
│       └── server.py    # FastAPI MCP server (ejecuta queries SQL)
│
│── src/
│   ├── agent/
│   │   └── nl2sql_langchain.py   # LangChain: prompt → SQL
│   ├── utils/
│   │   └── db_init.py            # Inicializa la base ventas.db desde CSV
│   └── postprocess/
│       └── charts.py             # Gráficos y exportación
│
│── requirements.txt
│── README.md
```

---

## ⚙️ Instalación

1. **Clonar el repositorio**  
   ```bash
   git clone https://github.com/tu-usuario/DataBase-Agente-Ventas.git
   cd DataBase-Agente-Ventas
   ```

2. **Crear entorno virtual**  
   ```bash
   python -m venv .venv
   source .venv/bin/activate     # Linux/Mac
   .venv\Scripts\activate        # Windows
   ```

3. **Instalar dependencias**  
   ```bash
   pip install -r requirements.txt
   ```

---

## 🗄️ Inicializar la base de datos

El script `db_init.py` crea `ventas.db` si no existe y carga datos desde `ventas.csv`.

```bash
python src/utils/db_init.py
```

Puedes explorar la base en **VSCode** instalando la extensión **SQLite Viewer**.

---

## 🌐 Levantar el servidor MCP

Ejecuta el servidor FastAPI (Persona B):

```bash
uvicorn mcp_connectors.sql_connector.server:app --reload --port 3000
```

Abre en el navegador:  
👉 [http://localhost:3000/docs](http://localhost:3000/docs) para probar la API.

Ejemplo con `curl`:

```bash
curl -X POST http://localhost:3000/sql_query -H "Content-Type: application/json" -d '{"query": "SELECT * FROM ventas LIMIT 5;"}'
```

---

## 🤖 Usar el agente con LangChain

Ejemplo (Persona A): convertir pregunta → SQL → ejecutar.

```bash
python src/agent/nl2sql_langchain.py
```

Salida esperada:
```text
Pregunta: ¿Cuáles son los productos más vendidos en Medellín?

SQL generado:
SELECT producto, SUM(cantidad) AS total_vendido
FROM ventas
WHERE sede='Medellín'
GROUP BY producto
ORDER BY total_vendido DESC
LIMIT 5;

Resultados:
[{"producto": "Laptop", "total_vendido": 12}, {"producto": "Celular", "total_vendido": 9}, ...]
```

---

## 📊 Post-procesamiento 

- Mostrar resultados en **tablas**.  
- Generar **gráficos con matplotlib**.  
- Exportar a **CSV/Excel**.  

Ejemplo (pendiente en `charts.py`):
```bash
python src/postprocess/charts.py
```

---

## 🚀 Tecnologías usadas

- **FastAPI + Uvicorn** → servidor MCP 
- **SQLite3 + Pandas** → base de datos y carga de CSV  
- **LangChain** → traducción prompt → SQL  
- **Matplotlib + OpenPyXL** → gráficos y exportación 

---

## 👥 Roles en el proyecto

- **Persona A (Agente)**: Traduce preguntas → SQL (LangChain/Vanna).  
- **Persona B (DB + Conector)**: Prepara BD y servidor MCP.  
- **Persona C (Post-procesador)**: Muestra resultados, gráficos, archivos.  

---

## ✅ Estado actual

- [x] Base `ventas.db` creada con datos de ejemplo.  
- [x] Servidor MCP disponible en `/sql_query`.  
- [x] LangChain puede generar queries SQL.  
- [ ] Gráficos y exportación en desarrollo  
