# 📊 DataBase-Agente-Ventas

Un proyecto de **agente inteligente** que permite:
- Convertir preguntas en **lenguaje natural** en consultas **SQL**.  
- Ejecutar esas consultas contra una base **SQLite** a través de un servidor **MCP con FastAPI**.  
- Procesar los resultados y generar **gráficos en PNG** automáticamente.  

---

## 👥 Componentes

- **Santiago Vega → `core_agent.py`**  
  Convierte lenguaje natural → SQL seguro usando **LangChain + Ollama**.

- **Felipe Gomez → `server.py`**  
  MCP server con **FastAPI** que recibe queries en JSON, los ejecuta en la BD `ventas.db` y devuelve resultados en JSON.

- **Yamir Coronado → `charts.py`**  
  Procesa resultados JSON → genera **gráficos con Matplotlib** y los guarda como PNG.

- **`app.py` (integración final)**  
  Orquesta todo:  
  1. Recibe un prompt en lenguaje natural.  
  2. Lo transforma en SQL (CoreAgent).  
  3. Envía la consulta al MCP (server.py).  
  4. Muestra resultados en consola.  
  5. Guarda un gráfico en la carpeta `grafico_consultas/`.

---

## 📂 Estructura del proyecto

```
DataBase-Agente-Ventas/
│── app.py                        # Aplicación principal
│── requirements.txt               # Dependencias del proyecto
│
├── data/
│   └── ventas.db                 # Base de datos SQLite
│
├── mcp_connectors/
│   └── sql_connector/
│       └── server.py             # MCP Server con FastAPI
│
├── src/
│   ├── agent/
│   │   └── core_agent.py         # Agente de lenguaje natural → SQL
│   └── postprocess/
│       └── charts.py             # Postprocesamiento y gráficos
│
└── grafico_consultas/            # Carpeta donde se guardan los gráficos generados
```

---

## ⚙️ Instalación

1. Clonar el repositorio:
```bash
git clone https://github.com/JuanF-Gomez/DataBase-Agente-Ventas.git
cd DataBase-Agente-Ventas
```

2. Crear y activar entorno virtual:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Instalar dependencias:
```bash
pip install -r requirements.txt
```

---

## 🚀 Ejecución

## 📌 Notas importantes

- El **modelo Ollama** debe estar corriendo antes de usar el agente:
```bash
ollama serve
ollama pull mistral
```

- Si prefieres usar **OpenAI** en lugar de Ollama, cambia la importación en `core_agent.py`.

En terminal:
```bash
streamlit run app.py
```

### 3. Flujo esperado
1. La app pedirá una **pregunta en lenguaje natural**:  
   ```
   💬 Escribe tu consulta en lenguaje natural: Top 5 productos mas vendidos en medellin

2. El agente la convierte a SQL y la envía al MCP.  

3. Se muestra el SQL generado:  
   ```sql
   SELECT producto, SUM(cantidad) as total_ventas
   FROM ventas
   WHERE sede = 'medellin'
   GROUP BY producto
   ORDER BY total_ventas DESC
   LIMIT 5;
   ```

4. Se genera el gráfico seleccionado automáticamente.
   

---

## 🧩 Tecnologías usadas

- **Python 3.13+**
- **LangChain** (`langchain`, `langchain-community`, `langchain-ollama`)
- **Ollama** (`mistral` como modelo local)
- **FastAPI** + **Uvicorn**
- **SQLite3**
- **Pandas / Matplotlib / Plotly**
- **Requests**
- **Sreamlit**
- **Unidecode**



