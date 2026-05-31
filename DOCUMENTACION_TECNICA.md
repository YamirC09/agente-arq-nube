# Documentación Técnica — Agente Inteligente de Análisis de Ventas

**Materia:** Arquitectura en la Nube  
**Integrantes:** Santiago Vega · Felipe Gomez · Yamir Coronado  
**Repositorio:** https://github.com/JuanF-Gomez/DataBase-Agente-Ventas  
**Fecha:** Mayo 2026

---

## 1. Descripción General

Este proyecto implementa un **agente de inteligencia artificial** que permite a los usuarios consultar una base de datos de ventas utilizando **lenguaje natural** en español. El sistema elimina la necesidad de conocer SQL: el usuario escribe una pregunta como *"¿Cuáles son los 5 productos más vendidos en Medellín?"* y el agente genera automáticamente la consulta SQL correcta, la ejecuta y presenta los resultados en forma de tabla y gráfico interactivo.

El enfoque del proyecto es **Open**: cada integrante aportó desde su área de conocimiento (programación backend, APIs, procesamiento de datos), integrándose en una solución funcional end-to-end.

---

## 2. Problema que Resuelve

En entornos empresariales, el análisis de datos de ventas suele requerir conocimiento técnico en SQL y herramientas de BI. Este agente democratiza el acceso a la información al permitir que cualquier persona, sin conocimiento técnico, pueda extraer insights de una base de datos mediante preguntas en lenguaje cotidiano.

---

## 3. Arquitectura del Sistema

El sistema sigue una **arquitectura de microservicios en capas**, donde cada componente tiene una responsabilidad única y se comunica con los demás a través de interfaces bien definidas.

```
┌─────────────────────────────────────────────────────────────────┐
│                     USUARIO (Navegador)                         │
│              Pregunta en lenguaje natural                       │
└──────────────────────────┬──────────────────────────────────────┘
                           │  HTTP (Streamlit)
┌──────────────────────────▼──────────────────────────────────────┐
│               CAPA DE PRESENTACIÓN — app.py                     │
│         Streamlit + Plotly  │  Dashboard Web Interactivo        │
└──────────────────────────┬──────────────────────────────────────┘
                           │  Llamada interna (Python)
┌──────────────────────────▼──────────────────────────────────────┐
│              CAPA DE IA — core_agent.py                         │
│   LangChain + Ollama (Mistral)  │  NL → SQL + Sanitización      │
└──────────────────────────┬──────────────────────────────────────┘
                           │  HTTP REST  POST /sql_query
┌──────────────────────────▼──────────────────────────────────────┐
│          CAPA DE SERVICIOS — server.py (MCP Connector)          │
│              FastAPI + Uvicorn  │  Puerto 3000                  │
└──────────────────────────┬──────────────────────────────────────┘
                           │  SQLite3
┌──────────────────────────▼──────────────────────────────────────┐
│                CAPA DE DATOS — ventas.db                        │
│           SQLite  │  Tabla: ventas (7 columnas)                 │
└─────────────────────────────────────────────────────────────────┘
```

### Flujo de datos completo

1. El usuario escribe una pregunta en español en la interfaz Streamlit.
2. `CoreAgent.nl_to_sql()` construye un prompt estructurado con el esquema de la tabla y lo envía al LLM Mistral (via Ollama).
3. El LLM devuelve una consulta SQL que el agente **sanitiza**: verifica que sea un SELECT, elimina comandos peligrosos (DROP, DELETE, INSERT, etc.) y aplica un LIMIT de seguridad.
4. El SQL sanitizado se ejecuta directamente contra `ventas.db` a través del `SQLConnector`.
5. Los resultados se devuelven como un `DataFrame` de Pandas.
6. La interfaz Streamlit muestra los datos en tabla y genera un gráfico interactivo con Plotly según el tipo seleccionado por el usuario.

---

## 4. Componentes del Sistema

### 4.1 `core_agent.py` — Agente de IA (Santiago Vega)

**Responsabilidad:** Convertir lenguaje natural en SQL válido y seguro.

**Clases principales:**

| Clase | Rol |
|---|---|
| `PromptTemplate` | Construye el prompt estructurado que guía al LLM |
| `SQLConnector` | Gestiona la conexión y consultas a SQLite |
| `CoreAgent` | Orquesta NL→SQL, sanitización y ejecución |

**Prompt Engineering:** El template de prompt incluye instrucciones estrictas al LLM:
- Usar exclusivamente sintaxis SQLite (sin `YEAR()`, `MONTH()`, sino `strftime()`)
- Definir semántica precisa de "ventas" (`SUM(cantidad * precio)`)
- Prohibir explícitamente DDL y DML destructivo
- Proporcionar un ejemplo correcto de consulta

**Sanitización de SQL (`_sanitize_sql`):**
- Extrae solo el primer `SELECT` del texto generado
- Bloquea palabras clave prohibidas: `drop`, `delete`, `update`, `insert`, `alter`, `create`
- Limita resultados a 100 filas si no hay `LIMIT` explícito
- Normaliza acentos con `unidecode` para compatibilidad con la BD

---

### 4.2 `server.py` — MCP Connector con FastAPI (Felipe Gomez)

**Responsabilidad:** Microservicio REST que expone la base de datos como servicio.

**Endpoints:**

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/sql_query` | Recibe JSON `{"query": "..."}`, ejecuta SQL y retorna `{"results": [...]}` |
| POST | `/postprocess` | Recibe JSON con resultados y retorna gráfico en Base64 |

**Características:**
- Patrón **stateless**: no guarda estado entre peticiones (principio cloud-native)
- `conn.row_factory = sqlite3.Row` para serializar resultados como diccionarios JSON
- Manejo de errores con respuestas JSON estructuradas
- Desacoplado del agente: cualquier cliente HTTP puede consumirlo

**Ejecución del servidor:**
```bash
uvicorn mcp_connectors.sql_connector.server:app --host 0.0.0.0 --port 3000 --reload
```

---

### 4.3 `charts.py` — Postprocesamiento y Visualización (Yamir Coronado)

**Responsabilidad:** Transformar resultados JSON en gráficos.

**Funciones:**

| Función | Descripción |
|---|---|
| `generate_dataframe_from_json()` | Convierte la respuesta JSON del MCP en un DataFrame de Pandas |
| `plot_bar()` | Genera gráfico de barras con Matplotlib, retorna imagen en Base64 |
| `process_json_and_generate_chart()` | Pipeline completo: JSON → DataFrame → gráfico → Base64 |

El uso de **Base64** para codificar las imágenes permite transportar gráficos dentro de respuestas JSON, lo que es un patrón estándar en APIs REST que retornan contenido binario.

---

### 4.4 `app.py` — Interfaz y Orquestador (Integración)

**Responsabilidad:** Capa de presentación e integración de todos los componentes.

**Características:**
- Interfaz web con **Streamlit**: área de texto para consultas, selector de tipo de gráfico, botón de ejecución
- Detección automática de columnas numéricas y categóricas para ejes X/Y
- Agrupación automática de datos duplicados (`groupby + sum`) antes de graficar
- 4 tipos de gráficos interactivos con Plotly: Barras, Líneas, Torta, Área
- Manejo de errores con mensajes amigables al usuario

---

### 4.5 `db_init.py` — Inicialización de Datos

**Responsabilidad:** Carga inicial de la base de datos desde CSV.

Crea la tabla `ventas` con el siguiente esquema:

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | INTEGER PRIMARY KEY | Identificador único |
| `vendedor` | TEXT | Nombre del vendedor |
| `sede` | TEXT | Ciudad/sede de la venta |
| `producto` | TEXT | Nombre del producto |
| `cantidad` | INTEGER | Unidades vendidas |
| `precio` | REAL | Precio unitario |
| `fecha` | TEXT | Fecha de la transacción |

---

## 5. Tecnologías Utilizadas

| Tecnología | Versión | Rol en el proyecto |
|---|---|---|
| **Python** | 3.13+ | Lenguaje base del proyecto |
| **LangChain** | latest | Framework para orquestar el LLM |
| **Ollama + Mistral** | latest | LLM local para generación de SQL |
| **FastAPI** | latest | Framework para el microservicio REST |
| **Uvicorn** | latest | Servidor ASGI para FastAPI |
| **SQLite3** | stdlib | Base de datos embebida |
| **Pandas** | latest | Manipulación de datos tabulares |
| **Matplotlib** | latest | Generación de gráficos estáticos (PNG/Base64) |
| **Plotly** | latest | Gráficos interactivos en la web |
| **Streamlit** | latest | Framework de interfaz web |
| **Unidecode** | latest | Normalización de caracteres Unicode |
| **Pydantic** | latest | Validación de esquemas de entrada en FastAPI |
| **Requests** | latest | Cliente HTTP |

---

## 6. Relación con Conceptos de Arquitectura en la Nube

### 6.1 Arquitectura de Microservicios

El proyecto aplica el patrón de microservicios al separar responsabilidades en componentes independientes que se comunican por HTTP/JSON. El `server.py` es un microservicio autónomo: puede desplegarse, escalarse y actualizarse de forma independiente al agente o la interfaz.

### 6.2 API REST como Contrato de Integración

El endpoint `POST /sql_query` actúa como contrato entre el agente de IA y la capa de datos. Este desacoplamiento permite reemplazar SQLite por cualquier base de datos relacional (PostgreSQL, MySQL, Amazon RDS) sin modificar el agente ni la interfaz.

### 6.3 Stateless Design

El microservicio FastAPI no mantiene estado entre peticiones. Cada llamada a `/sql_query` es independiente y contiene toda la información necesaria para ejecutarse. Este principio es fundamental para el escalado horizontal en entornos cloud.

### 6.4 LLM como Servicio (AIaaS)

El uso de Ollama con Mistral en local simula el patrón **AI as a Service**. En un despliegue productivo en la nube, este componente se reemplazaría por:
- **AWS Bedrock** (Amazon)
- **Azure OpenAI Service** (Microsoft)
- **Vertex AI** (Google Cloud)

### 6.5 Separación de Preocupaciones (SoC)

Cada capa del sistema tiene una única responsabilidad, lo que facilita el mantenimiento, las pruebas independientes y el despliegue diferenciado — principio central de las arquitecturas cloud-native.

### 6.6 Seguridad por Diseño

La sanitización del SQL generado por IA es un control de seguridad crítico. El agente aplica el **principio de mínimo privilegio**: solo permite operaciones de lectura (SELECT), rechaza cualquier intento de modificación o destrucción de datos, y limita el volumen de resultados retornados.

---

## 7. Propuesta de Migración a la Nube

| Componente Actual | Servicio Cloud Equivalente |
|---|---|
| Ollama + Mistral (local) | AWS Bedrock / Azure OpenAI / Vertex AI |
| SQLite (`ventas.db`) | Amazon RDS / Google Cloud SQL / Azure SQL Database |
| FastAPI en local | AWS Lambda + API Gateway / Google Cloud Run |
| Streamlit local | Streamlit Community Cloud / AWS Amplify |
| Archivos de gráficos locales | Amazon S3 / Google Cloud Storage |
| Ejecución manual | AWS ECS / Google Kubernetes Engine (GKE) |

---

## 8. Estructura del Proyecto

```
DataBase-Agente-Ventas/
│
├── app.py                              # Orquestador e interfaz Streamlit
├── requirements.txt                    # Dependencias del proyecto
│
├── data/
│   ├── ventas.db                       # Base de datos SQLite
│   └── ventas.csv                      # Datos fuente (carga inicial)
│
├── mcp_connectors/
│   └── sql_connector/
│       └── server.py                   # Microservicio FastAPI (MCP Connector)
│
├── src/
│   ├── agent/
│   │   ├── core_agent.py               # Agente NL → SQL (LangChain + Ollama)
│   │   └── test_core_agent.py          # Tests del agente
│   ├── postprocess/
│   │   ├── charts.py                   # Generación de gráficos
│   │   └── test_charts.py              # Tests del postprocesamiento
│   └── utils/
│       └── db_init.py                  # Inicialización de la base de datos
│
└── grafico_consultas/                  # Gráficos generados (salida)
```

---

## 9. Instrucciones de Instalación y Ejecución

### Requisitos previos

- Python 3.13+
- [Ollama](https://ollama.com) instalado

### Paso 1 — Clonar el repositorio

```bash
git clone https://github.com/JuanF-Gomez/DataBase-Agente-Ventas.git
cd DataBase-Agente-Ventas
```

### Paso 2 — Entorno virtual e instalación de dependencias

```bash
python3 -m venv .venv
source .venv/bin/activate        # Linux/Mac
# .venv\Scripts\activate         # Windows
pip install -r requirements.txt
```

### Paso 3 — Verificar el modelo de IA

Verificar que Ollama está corriendo y que el modelo `mistral` está disponible:

```bash
ollama list
```

Si `mistral` no aparece en la lista, descargarlo:

```bash
ollama pull mistral
```

Si Ollama no está corriendo, iniciarlo en una terminal separada:

```bash
ollama serve
```

> **Nota:** Si aparece el error `address already in use`, Ollama ya está corriendo en segundo plano — continúa al siguiente paso.

### Paso 4 — Verificar la base de datos

```bash
python3 -c "import sqlite3; conn = sqlite3.connect('data/ventas.db'); print(conn.execute('SELECT COUNT(*) FROM ventas').fetchone()); conn.close()"
```

Debe mostrar el número de registros cargados, por ejemplo: `(200,)`

Si la base de datos está vacía, inicializarla:

```bash
python3 src/utils/db_init.py
```

### Paso 5 — Ejecutar la aplicación

Con el entorno virtual activado:

```bash
streamlit run app.py
```

La interfaz estará disponible en `http://localhost:8501`

> **Nota:** Si al ejecutar una consulta aparece el error `model requires more system memory than is currently available`, Ollama está intentando usar la GPU y no tiene suficiente memoria. Solución: detener Ollama y reiniciarlo forzando CPU:
> ```bash
> OLLAMA_NUM_GPU=0 ollama serve
> ```

### Paso 6 — Probar el sistema

Una vez abierta la interfaz en el navegador:

1. Escribir una consulta en lenguaje natural en el campo de texto
2. Seleccionar un tipo de gráfico (se recomienda **Barras** para la primera prueba)
3. Presionar **Ejecutar consulta**

Consultas de prueba recomendadas:

| Consulta | Tipo de gráfico sugerido |
|---|---|
| `ventas totales por sede` | Barras |
| `top 5 productos más vendidos` | Barras |
| `ventas por mes` | Líneas |
| `vendedor con más ingresos` | Torta |

---

## 10. Ejemplos de Uso

| Consulta en lenguaje natural | SQL generado |
|---|---|
| "Top 5 productos más vendidos en Medellín" | `SELECT producto, SUM(cantidad) as total FROM ventas WHERE unaccent(sede) = 'medellin' GROUP BY producto ORDER BY total DESC LIMIT 5;` |
| "Ventas totales por mes en 2024" | `SELECT strftime('%m', fecha) as mes, SUM(cantidad*precio) as total_ventas FROM ventas WHERE strftime('%Y', fecha) = '2024' GROUP BY mes ORDER BY mes;` |
| "Vendedor con más ingresos" | `SELECT vendedor, SUM(cantidad*precio) as ingresos FROM ventas GROUP BY vendedor ORDER BY ingresos DESC LIMIT 1;` |

---

## 11. Decisiones de Diseño Destacadas

**¿Por qué Ollama con Mistral en lugar de OpenAI?**
Para evitar costos de API durante el desarrollo y mantener los datos locales. El código admite cambiar a OpenAI modificando una sola importación en `core_agent.py`.

**¿Por qué SQLite en lugar de PostgreSQL?**
SQLite no requiere servidor dedicado, lo que simplifica la instalación y el desarrollo local. La arquitectura está diseñada para que el cambio a una BD en la nube sea transparente: solo afecta el `SQLConnector` y el `server.py`.

**¿Por qué FastAPI para el MCP Connector?**
FastAPI genera documentación automática (Swagger UI en `/docs`), valida entradas con Pydantic y tiene alto rendimiento asíncrono — características clave para servicios cloud.

**¿Por qué Streamlit para la interfaz?**
Permite construir dashboards de datos con pocas líneas de Python, ideal para prototipos y MVPs. En producción se reemplazaría por React o Vue con la misma API backend.

---

*Documentación generada con asistencia de IA — Claude (Anthropic) — Mayo 2026*
