# Ya viene: caso de estudio

[README](../README.md) · [Producción](production.md) · [Resultados](results.md)

Ya viene muestra en cuánto llega el bus a una parada, en tres líneas troncales de Quito (Trolebús C1 y C4, Ecovía E1). **Los buses y su GPS son simulados.** Las rutas y paradas vienen de OpenStreetMap. Todo corre en un portátil con Docker Compose.

## El problema y sus restricciones

- El pasajero necesita saber cuándo llega el bus. Un minuto exacto y equivocado es peor que un rango honesto.
- El GPS llega repetido, tarde, con ruido, o no llega.
- El orden importa por vehículo: un bus no debe retroceder.
- Todo debe correr en una sola máquina. Docker tenía unos 8 GB compartidos.
- Objetivo de diseño para la carga: 2 000 posiciones por segundo.

## Atributos de calidad

| Atributo | Meta | Cómo se mide | Resultado |
|---|---|---|---|
| Rendimiento de ingesta | 2 000 posiciones aceptadas por segundo durante 60 s | k6 (`node load/load.mjs`) | [Unas 2 000 en 9 de 10 corridas; 1 946,7 en la peor](results.md#prueba-de-carga) |
| Latencia de ingesta | p95 < 200 ms | k6, a través del proxy | [Cumple en 8 de 10 (7 a 130 ms). Las otras dos: 208 ms y 2,3 s](results.md#prueba-de-carga) |
| Errores de ingesta | < 1 % | k6 | [0 % en 9 de 10; 2,2 % en una](results.md#prueba-de-carga) |
| Retraso hasta la pantalla | Sin umbral formal | Desde que k6 arma el lote hasta que la posición llega por WebSocket | [p95 de 0,11 a 1,2 s en 9 de 10; 6,6 s en una](results.md#prueba-de-carga) |
| Relevo tras una caída | Otro worker toma las particiones en menos de 7 s | `node load/crash.mjs` | [5,9 s en la última corrida](results.md#prueba-de-caída) |
| No perder la última posición | Todos los vehículos terminan en su último reporte | `node load/crash.mjs` | [Pasa: 400 de 400 vehículos](results.md#prueba-de-caída) |
| Trazabilidad | Una posición se ve en una sola traza en ingestion, tracking y live | `scripts/check_trace.py` | [Pasa: una traza con ingestion, tracking, live y arrivals](results.md#traza) |
| Calidad del rango | El rango contiene el 80 % de las llegadas simuladas | `GET /api/arrivals/v1/accuracy` | [84 a 87 %, tras 21 min de simulación. El error medio apenas mejora al de 18 km/h fijos](results.md#precisión-de-los-rangos) |

Dos garantías se comprueban con pruebas de integración, no con cifras: los eventos en cola sobreviven a un reinicio de Redis, y los eventos apartados se pueden reenviar. La integración continua está configurada para rechazar cambios incompatibles en los contratos.

## Contexto (C4 nivel 1)

```mermaid
flowchart LR
  P["Pasajero<br/>(web o móvil)"] -->|consulta llegadas| S["Ya viene"]
  O["Operador<br/>(página de operación)"] -->|ve el estado y provoca fallos| S
  G["GPS de los buses<br/>(simulado)"] -->|envía posiciones| S
  OSM["OpenStreetMap"] -.->|rutas y paradas, extraídas antes| S
```

## Contenedores (C4 nivel 2)

```mermaid
flowchart LR
  WEB["web y móvil"] -->|HTTP y WebSocket| EDGE["edge: Caddy"]
  SIM["simulator"] -->|posiciones| ING["ingestion"]
  EDGE -->|POST de posiciones| ING
  EDGE --> NET["network"]
  EDGE --> ARR["arrivals"]
  EDGE --> LIVE["live"]
  ING -->|positions.reported| R[("Redis Streams<br/>8 particiones por canal")]
  R --> TRK["tracking x2"]
  TRK -->|vehicles.moved| R
  R --> ARR
  ARR -->|arrivals.predicted| R
  R --> LIVE
  NET --> DB[("PostgreSQL + PostGIS<br/>un esquema y un rol por servicio")]
  TRK --> DB
  ARR --> DB
  TRK -.->|líneas al arrancar| NET
  ARR -.->|líneas al arrancar| NET
  LIVE -.->|líneas al arrancar| NET
  SIM -.->|líneas al arrancar| NET
```

`edge` también sirve la web. En Compose el simulador llama a `ingestion` directamente. Grafana es un perfil opcional. Más detalle en [architecture.md](architecture.md).

## Caída de un worker y relevo

Cada worker de `tracking` consume una partición solo mientras tiene su permiso (lease) en Redis (5 s, renovado cada 1,5 s). El nombre del consumidor es la partición, así que el siguiente dueño lee primero lo que quedó sin confirmar.

```mermaid
sequenceDiagram
  participant A as tracking A
  participant R as Redis
  participant DB as PostgreSQL
  participant B as tracking B
  participant L as live
  A->>R: lee la partición 3 con su permiso
  A->>R: publica vehicles.moved
  R->>L: vehicles.moved
  Note over A: cae antes de guardar y confirmar
  Note over R: el permiso vence (hasta 5 s)
  B->>R: toma el permiso de la partición 3
  B->>R: lee primero lo pendiente
  B->>DB: carga la última posición guardada
  B->>R: publica otra vez (mismo id de evento)
  R->>L: evento repetido
  Note over L: lo ignora, no es más nuevo
  B->>DB: guarda solo si recordedAt es más nuevo
  B->>R: confirma (XACK)
```

El orden es publicar, guardar y confirmar. Si la caída ocurre después de guardar, la reentrega se ignora por antigua, y el evento ya se había publicado. `arrivals` y `live` también descartan lo que no es más nuevo.

## Modos de fallo

| Qué falla | Qué ve el usuario | Cómo se recupera | Qué se pierde |
|---|---|---|---|
| Un worker de `tracking` | Los buses de sus particiones se detienen unos segundos | Otro worker toma el permiso. Docker reinicia el caído | Nada, mientras el stream conserve las entradas |
| `tracking` entero o muy lento | Los buses se detienen y desaparecen a los 60 s | Con más de 10 000 posiciones en cola, `ingestion` responde 503 con `Retry-After` | El simulador guarda hasta 2 000 reportes y descarta los más viejos |
| `arrivals` | No llegan predicciones nuevas y las viejas caducan. Los buses siguen moviéndose | El proceso sale y recarga su estado desde PostgreSQL | Predicciones durante la pausa |
| `arrivals` atrasado | Llegadas tarde o ausentes | Solo cuando baja el ritmo de entrada | Cada partición guarda unas 20 000 entradas. Lo más viejo se recorta sin aviso |
| `live` | La página avisa de la hora de los datos | El cliente se reconecta y `live` relee los últimos 90 s | Nada |
| Un cliente lento | Se le cierra la conexión (1013) | Reconecta y recibe un estado completo | Mensajes intermedios de ese cliente |
| Reinicio de Redis | Pausa en las actualizaciones | Los servicios se reconectan solos | Hasta el último segundo de escrituras (AOF `everysec`), incluso posiciones ya aceptadas |
| Redis lleno | Las posiciones reciben 503 | Liberar o ampliar memoria | Lo que el emisor no pueda reintentar |
| PostgreSQL | Los buses dejan de avanzar | `tracking` reintenta el lote y `arrivals` se reinicia | Nada mientras el stream conserve las entradas |
| Evento que no cumple el contrato | Nada | En `tracking` y `arrivals` va a `<canal>.dead` y se reenvía a mano. `live` lo omite | Nada en los dos primeros |
| Evento válido que hace fallar el código | Esa partición se detiene | No se recupera solo: hay que corregir el código | Si dura mucho, el recorte puede borrar eventos |
| `edge`, Redis o PostgreSQL (una sola instancia) | Caída total o parcial | Reinicio del contenedor | Límite aceptado en local, ver [production.md](production.md) |

## Decisiones, costo y alternativas

| Decisión | Costo | Alternativas descartadas |
|---|---|---|
| [Redis Streams con 8 particiones](adr/0001-redis-streams-instead-of-kafka.md) | La asignación de particiones es código propio. La retención depende de la memoria | Kafka (memoria y operación), RabbitMQ (sin particiones ordenadas simples) |
| [Permisos por partición](adr/0002-partition-leases.md) | Una partición se detiene cerca de 5 s tras una caída | Consumer groups simples (reparten un mismo vehículo y rompen el orden) |
| [Publicar, guardar, confirmar](adr/0003-publish-before-persist.md) | Hay duplicados. Todo consumidor debe ser idempotente | Guardar primero (pierde eventos), outbox (tabla, relé y retraso) |
| [Predecir un rango y medirlo](adr/0004-range-instead-of-minute.md) | La precisión describe la simulación, no el tráfico de Quito | Un minuto exacto, o un modelo complejo sin medición |
| [Una sola instancia de `arrivals`](adr/0005-single-arrivals-instance.md) | Las predicciones se pausan al reiniciar. Hoy no escala horizontalmente | Varias instancias (cada una aprendería de la mitad de los buses), deshacer cambios en memoria |

## Una historia de rendimiento

1. A 2 000 posiciones por segundo, `live` usaba un núcleo entero y [el p95 del retraso era 12,2 s](results.md#cómo-se-redujo-el-retraso).
2. La primera suposición fue mala. Un parser de Redis nativo, uvloop y dejar de calcular predicciones que no se publican (commit `e487257`) [no ayudaron: 34,4 s y 13,0 s](results.md#cómo-se-redujo-el-retraso).
3. Un perfil con clientes conectados mostró que cerca de un cuarto del trabajo de `live` era reconstruir mensajes que ya tenían el formato correcto.
4. Ahora los datos de cada evento se serializan una vez y los mensajes se arman alrededor de ese texto. [Con solo eso: 1,7 s, 8,8 s y 8,9 s](results.md#cómo-se-redujo-el-retraso).
5. Después se quitaron los spans cuando no hay telemetría y se dejó una vuelta del bucle por lote (commit `28eb262`). Con ese código, [el p95 quedó entre 0,11 y 1,2 s en nueve corridas y en 6,6 s en una](results.md#prueba-de-carga). No se aisló cuánto aportó cada cambio.

Una trampa de medición: dos corridas sobre un sistema ya en uso dieron un p95 cercano a 0,1 s. En la que se conservó el informe completo, [el servidor había cerrado los sockets y solo se había visto el 1 % de las posiciones](results.md#cómo-se-redujo-el-retraso). Un retraso solo vale junto a las posiciones vistas y los sockets cerrados.

El final no es "resuelto". [De 10 corridas completas, 8 cumplieron los umbrales](results.md#prueba-de-carga). Una falló la latencia por poco (p95 de 208 ms). Otra falló claramente: 2,2 % de errores y p95 de 2,3 s. La causa de esa variación no se encontró. 2 000 posiciones por segundo es el borde de lo que aguanta esta instalación, no una capacidad cómoda.

## Cuándo no usar esta arquitectura, y qué queda limitado

Los 48 buses simulados, con un reporte cada 2 s, son 24 posiciones por segundo. No necesitan microservicios ni particiones. Un monolito modular con PostgreSQL bastaría. Esta forma se justifica si la ingesta debe seguir en pie cuando el procesamiento cae, si hay que escalar piezas por separado, o si se quiere mostrar esos mecanismos, que es el caso aquí.

Límites:

- Datos simulados. La precisión no dice nada del tráfico real.
- Medido en un portátil, con carga uniforme y tres clientes WebSocket. No dice nada de un servidor ni de una red real.
- `live` procesa todos los eventos en un proceso. Más réplicas repartirían clientes, no ese trabajo. No se probó.
- `arrivals` no escala sin reparticionar por línea.
- La contrapresión de `ingestion` mira la cola de `tracking`, no la de `arrivals`.
- Redis, PostgreSQL y el proxy tienen una sola instancia.
