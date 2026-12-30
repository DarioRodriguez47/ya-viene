# 3. Publicar, después guardar, después confirmar

**Decisión.** Los manejadores publican el evento resultante, guardan el estado y confirman al final. Los identificadores de evento son deterministas.

**Por qué.** Si el estado se guardara primero, una caída antes de publicar haría que el reintento pareciera un duplicado y el evento se perdería. Un outbox también lo resuelve, pero añade una tabla, un relé y retraso a posiciones que caducan en segundos.

**Costo.** Los consumidores pueden ver el mismo evento dos veces, así que todos deben ser idempotentes.
