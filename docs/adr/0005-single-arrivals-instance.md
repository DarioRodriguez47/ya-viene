# 5. Una sola instancia activa de arrivals

**Decisión.** Ejecutar una sola instancia de `arrivals`. Mantiene en memoria las estadísticas por tramo, la calibración y los viajes, los escribe a la vez en PostgreSQL y los recarga al arrancar. Si falla al publicar o al guardar, el proceso sale y arranca de nuevo desde el estado guardado, en lugar de intentar deshacer cambios en memoria.

**Por qué.** Las particiones siguen al vehículo, pero las velocidades por tramo y la calibración pertenecen a la línea. Dos instancias aprenderían cada una de la mitad de los buses y se sobrescribirían entre sí. Un solo proceso atiende mucho más que la flota troncal de la ciudad.

**Costo.** Las predicciones se pausan mientras se reinicia; las posiciones de los buses siguen fluyendo. Para escalar, hay que reparticionar `vehicles.moved` por línea, de modo que una instancia sea dueña de todo lo que necesita una línea.
