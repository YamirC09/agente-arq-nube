# mi_agente_sql

### Cómo usar

```python
from mi_agente_sql.agent import CoreAgent

agent = CoreAgent(db_path="ventas.db")
respuesta = agent.handle_question("¿Cuál fue el total de ventas por mes?")
print(respuesta)
