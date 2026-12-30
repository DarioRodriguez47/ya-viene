# 4. Predecir un rango, y medirlo

**Decisión.** Cada llegada tiene una hora más temprana, una esperada y una más tardía, con el objetivo de contener el 80 % de las llegadas reales. El servicio guarda las predicciones, las compara con las llegadas observadas y publica el error, el error de la línea base y la cobertura.

**Por qué.** Un minuto exacto y equivocado destruye la confianza. Un modelo estadístico simple con un error medido es mejor que uno complejo sin medir.

**Costo.** La flota es simulada, así que la precisión publicada describe la simulación, no el tráfico de Quito. La interfaz lo dice.
