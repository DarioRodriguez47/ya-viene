# Resultados medidos

Tomados el 2026-12-29 (hora local) en un solo portátil: 13th Gen Intel Core i9-13900H, 20 CPU lógicas,
15,7 GiB de RAM, Windows 11; Docker 28.3.0 con 20 CPU y 7,6 GiB. Todos los datos son simulados.

## Resumen

- **Carga, 2 000 posiciones por segundo:** 8 de 10 corridas completas del código actual cumplieron los
  tres umbrales. Una falló el umbral de latencia por poco (p95 de 208 ms) y otra falló claramente
  (2,2 % de las peticiones fallaron, p95 de 2,3 s). **No se encontró la causa de esa variación.**
  Entiende 2 000 posiciones por segundo como el borde de lo que aguanta este montaje, no como una
  capacidad holgada.
- **Retraso hasta el socket en vivo:** p95 entre 0,11 y 1,2 s en nueve corridas, 6,6 s en la fallida.
- **Caída de un worker de tracking:** superada. Los 400 vehículos terminaron en su última posición
  informada, y las particiones del worker caído tuvieron nuevo dueño 5,9 s después de pedir el fallo.
- **Traza:** una posición aparece en una sola traza en ingestion, tracking, live y arrivals.
- La flota de la demo son 48 buses, unas 24 posiciones por segundo.

## Cómo ejecutarlo

Necesita Docker y Node 22. Los dos comandos construyen y levantan su propio entorno (proyecto de
Compose `yaviene-load`, edge en el puerto 8082) sin el simulador, imprimen un bloque Markdown como
los de abajo y terminan con código distinto de cero si fallan. Se ejecutaron en Windows; no se han
ejecutado en Linux.

```sh
node load/load.mjs     # prueba de carga: unos 3 minutos
node load/crash.mjs    # prueba de caída: menos de un minuto
docker compose -p yaviene-load down -v    # limpiar
```

Para una cifra de carga comparable, limpia antes para que la corrida empiece con streams y tablas
vacíos. `--no-up` usa el entorno tal como está. `EDGE_PORT` y `LOAD_PROJECT` llevan el entorno a
otro sitio.

La prueba de carga envía **lotes de 50 posiciones por petición** (40 peticiones por segundo en el
objetivo), de 4 000 vehículos sobre los recorridos de `data/network.json`, cada uno con un reporte
cada 2 s aproximadamente. Sube durante 30 s y se mantiene 60 s. La latencia la mide k6 a través del
proxy de entrada. El retraso de extremo a extremo va desde que se arma un lote hasta que k6 recibe la
posición en el WebSocket de la línea; los dos extremos usan el reloj del único proceso de k6. k6 está
fijado por digest en `load/load.mjs`.

## Prueba de carga

Commit `28eb262`, comando `node load/load.mjs`: subida de 30 s, 60 s mantenidos a 2 000 posiciones
por segundo, lotes de 50, 4 000 vehículos. Cada corrida empezó con un entorno vacío. Estas son todas
las corridas completas hechas con ese código, en orden. Todas mantuvieron abiertos sus sockets en vivo.

| Corrida | Aceptadas/s | Peticiones fallidas | Ingesta p50 / p95 | Retraso p50 / p95 / máx. | Vistas en el socket | Cola máxima de arrivals | Umbrales |
|---|---|---|---|---|---|---|---|
| 1 | unas 2 000 | 0 % | p95 8 ms | 62 / 114 / 641 ms | 100 % | 2 374 | cumplidos |
| 2 | unas 2 000 | 0 % | p95 60 ms | 73 / 390 / 731 ms | 100 % | 7 703 | cumplidos |
| 3 | unas 2 000 | 0 % | p95 7 ms | 60 / 111 / 261 ms | 100 % | 992 | cumplidos |
| 4 | unas 2 000 | 0 % | p95 30 ms | 73 / 714 / 1 056 ms | 100 % | 11 096 | cumplidos |
| 5 | 1 946,7 | 2,189 % | 10,3 / 2 285,8 ms | 112 / 6 636 / 12 498 ms | 97,39 % | 56 468 | **todos fallados** |
| 6 | 2 000,0 | 0 % | 8,6 / 130,0 ms | 95 / 927 / 1 501 ms | 100 % | 19 140 | cumplidos |
| 7 | 2 000,0 | 0 % | 6,2 / 35,2 ms | 74 / 262 / 714 ms | 100 % | 7 137 | cumplidos |
| 8 | 2 000,8 | 0 % | 13,1 / 208,3 ms | 147 / 1 202 / 2 154 ms | 100 % | 32 172 | **latencia fallada** |
| 9 | 2 000,8 | 0 % | 6,1 / 28,6 ms | 71 / 177 / 640 ms | 100 % | 6 459 | cumplidos |
| 10 | 2 000,0 | 0 % | 5,1 / 38,6 ms | 70 / 244 / 538 ms | 100 % | 6 947 | cumplidos |

Umbrales: al menos 118 800 posiciones aceptadas en el tramo mantenido, menos de 1 % de peticiones
fallidas, p95 de ingesta menor de 200 ms. El retraso no tiene umbral en la prueba.

### Qué se descartó sobre la variación

- La corrida 8 se muestreó cada pocos segundos: Redis no informó ningún fsync retrasado, y los
  contadores de presión de la máquina virtual de Docker no mostraron esperas por memoria y, como
  mucho, cerca de 4 % por CPU y 2 % por disco.
- El procesador se mantuvo cerca del 86 % de su frecuencia nominal bajo carga en las corridas 9 y 10,
  que pasaron, y cerca del 85 % en la corrida 8, que no. La frecuencia no explica la diferencia.
- La corrida 5 no se muestreó, así que su causa se desconoce. Cuando una corrida va mal, la cola de
  arrivals también es alta, pero no se estableció cuál de las dos causa la otra.

## Prueba de caída

Commit `28eb262`, comando `node load/crash.mjs`, 2026-12-30T00:31Z: 400 vehículos, un reporte cada uno
por segundo, detenidos 2 s después del fallo.

| Medida | Resultado |
|---|---|
| Veredicto | superada |
| Desde que se pide el fallo hasta que todas las particiones del worker caído tienen nuevo dueño | 5,9 s |
| Cola de tracking vaciada | sí |
| Vehículos que reportaron / envíos fallidos | 400 de 400 / 0 |
| Vehículos ausentes del estado en vivo, o por detrás de su último reporte | 0 |
| Mayor distancia entre una posición mostrada y la informada | 0,0 m |

Una corrida anterior, en el commit `153b1ac`, tardó 5,2 s.

## Traza

Con `infra/observability.env`, `python scripts/check_trace.py` en el commit `28eb262` envió una
posición y encontró una sola traza con ingestion, tracking, live y arrivals.

## Precisión de los rangos

`GET /api/arrivals/v1/accuracy` a las 2026-12-30T01:02Z, unos 21 minutos después de empezar con una
base de datos vacía y los 48 buses simulados. Mientras tanto corrían otras pruebas en la máquina. La
meta es que el 80 % de las llegadas caigan dentro del rango predicho.

| Minutos de antelación | Llegadas medidas | Dentro del rango | Error medio | Error medio suponiendo 18 km/h |
|---|---|---|---|---|
| 0 a 3 | 442 | 84,4 % | 19,6 s | 21,7 s |
| 3 a 10 | 374 | 84,8 % | 44,8 s | 48,9 s |
| 10 a 30 | 195 | 87,2 % | 78,2 s | 79,1 s |

Los rangos contienen algo más de lo previsto, así que son un poco más anchos de lo necesario. Tras
este poco tiempo, el modelo supera a la velocidad constante solo en un 1 a 10 %. Esto describe la
simulación, no el tráfico de Quito.

## Cómo se redujo el retraso

Las primeras versiones tardaban segundos en mostrar una posición a este ritmo. Mismo perfil, entorno
limpio:

| Código | Cambio | Retraso p95 |
|---|---|---|
| `153b1ac` | Antes | 12,2 s |
| `e487257` | Parser de Redis nativo, uvloop, sin predicciones que no se publican | 34,4 s y 13,0 s |
| Copia de trabajo | La carga ya validada se envía tal cual | 1,7 s, 8,8 s y 8,9 s |
| `28eb262` | Además, sin spans cuando no hay telemetría y una sola vuelta del bucle de eventos por lote | las diez corridas de arriba |

- El primer cambio no ayudó: **la suposición era errónea**. Un perfil tomado con clientes conectados
  mostró en qué se iba el tiempo. `live` usaba un núcleo entero, y cerca de un cuarto reconstruía
  mensajes que ya tenían el formato correcto.
- No se aisló el efecto de cada cambio posterior, y la variación entre corridas es grande.
- **Una trampa:** dos corridas sobre un entorno ya en uso dieron un p95 cercano a 0,1 s. En la que se
  conservó el informe completo, el servidor había cerrado los sockets de la prueba y solo se había
  visto el 1 % de las posiciones. Un retraso solo vale junto a la proporción de posiciones vistas y
  los sockets cerrados, por eso el informe los imprime juntos.
- Antes de todo esto, tres corridas con entre 5 y 13 contenedores de otros proyectos en ejecución
  fallaron todos los umbrales, con entre 3,5 y 13,7 % de peticiones fallidas.

No hecho, y no medido: dividir `live` por línea, y particionar `vehicles.moved` por línea para que
arrivals pueda escalar ([ADR 5](adr/0005-single-arrivals-instance.md)).

## Prueba de que las pruebas pueden fallar

- Carga: `LOAD_P95_MS=1 LOAD_RAMP=5 LOAD_HOLD=10 node load/load.mjs --no-up` informó
  `p(95)<1` **MISSED** (medido 17,4 ms) y terminó con código 99. En PowerShell, define las
  variables con `$env:NAME = "value"`.
- Caída: con un único worker de tracking cuyo reinicio se desactivó
  (`docker update --restart=no`), `node load/crash.mjs --no-up` informó **FAILED**: sin relevo
  en 30 s, cola sin vaciar, 400 de 400 vehículos ausentes del estado en vivo (para entonces sus
  posiciones habían caducado), código de salida 1.

## Límites

- Un solo portátil con Docker Desktop sobre Windows; k6, los servicios, Redis y PostgreSQL lo
  comparten. Nada de esto dice qué haría un servidor, ni una red real entre los dispositivos y el edge.
- La carga es uniforme: posiciones válidas, ritmo constante, tres clientes WebSocket, uno por línea.
- Diez corridas en una misma tarde no son una distribución, y variaron mucho (ver arriba).
- Las colas se muestrean aproximadamente una vez por segundo, así que los máximos son cotas
  inferiores.
- La prueba de caída demuestra que sobrevive la **última** posición de cada vehículo, no que se haya
  procesado cada evento intermedio, y no comprueba las llegadas. Su tolerancia de 50 m es por el
  ajuste al recorrido: tracking prefiere el punto menos avanzado dentro de 45 m donde un recorrido
  pasa dos veces cerca de sí mismo. La hora y el viaje del reporte deben coincidir exactamente.
- El tiempo de relevo incluye el vencimiento del permiso (lease) del worker caído (hasta 5 s) y se
  mide consultando cada 100 ms.
