# 1. Redis Streams en lugar de Kafka

**Decisión.** Usar Redis Streams con 8 particiones explícitas por canal.

**Por qué.** Necesitamos orden por vehículo, reproducir eventos tras una caída y medir el atraso de los consumidores. Los streams dan las tres cosas, y todo el sistema debe correr en un portátil. RabbitMQ no ofrece particiones ordenadas simples; Kafka cuesta memoria y operación que esta carga no justifica.

**Costo.** La asignación de particiones es cosa nuestra (ver ADR 2). La retención está limitada por la memoria. Más allá de lo que rinde aproximadamente un nodo de Redis, Kafka pasa a ser la opción correcta; solo cambiaría `libs/platform`.
