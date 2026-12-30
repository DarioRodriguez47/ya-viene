# Ya viene: caso de estudio / case study

[Español](#español) · [English](#english) · [README](../README.md) · [Producción / Production](production.md) · [Resultados / Results](results.md)

## Español

Ya viene muestra en cuánto llega el bus a una parada, en tres líneas troncales de Quito (Trolebús C1 y C4, Ecovía E1). **Los buses y su GPS son simulados.** Las rutas y paradas vienen de OpenStreetMap. Todo corre en un portátil con Docker Compose.

### El problema y sus restricciones

- El pasajero necesita saber cuándo llega el bus. Un minuto exacto y equivocado es peor que un rango honesto.
- El GPS llega repetido, tarde, con ruido, o no llega.
- El orden importa por vehículo: un bus no debe retroceder.
- Todo debe correr en una sola máquina. Docker tenía unos 8 GB compartidos.
- Objetivo de diseño para la carga: 2 000 posiciones por segundo.

### Atributos de calidad

| Atributo | Meta | Cómo se mide | Resultado |
|---|---|---|---|
| Rendimiento de ingesta | 2 000 posiciones aceptadas por segundo durante 60 s | k6 (`node load/load.mjs`) | [Unas 2 000 en 9 de 10 corridas; 1 946,7 en la peor](results.md#load-test) |
| Latencia de ingesta | p95 < 200 ms | k6, a través del proxy | [Cumple en 8 de 10 (7 a 130 ms). Las otras dos: 208 ms y 2,3 s](results.md#load-test) |
| Errores de ingesta | < 1 % | k6 | [0 % en 9 de 10; 2,2 % en una](results.md#load-test) |
| Retraso hasta la pantalla | Sin umbral formal | Desde que k6 arma el lote hasta que la posición llega por WebSocket | [p95 de 0,11 a 1,2 s en 9 de 10; 6,6 s en una](results.md#load-test) |
| Relevo tras una caída | Otro worker toma las particiones en menos de 7 s | `node load/crash.mjs` | [5,9 s en la última corrida](results.md#crash-test) |
| No perder la última posición | Todos los vehículos terminan en su último reporte | `node load/crash.mjs` | [Pasa: 400 de 400 vehículos](results.md#crash-test) |
| Trazabilidad | Una posición se ve en una sola traza en ingestion, tracking y live | `scripts/check_trace.py` | [Pasa: una traza con ingestion, tracking, live y arrivals](results.md#trace) |
| Calidad del rango | El rango contiene el 80 % de las llegadas simuladas | `GET /api/arrivals/v1/accuracy` | [84 a 87 %, tras 21 min de simulación. El error medio apenas mejora al de 18 km/h fijos](results.md#accuracy-of-the-ranges) |

Dos garantías se comprueban con pruebas de integración, no con cifras: los eventos en cola sobreviven a un reinicio de Redis, y los eventos apartados se pueden reenviar. La integración continua está configurada para rechazar cambios incompatibles en los contratos.

### Contexto (C4 nivel 1)

```mermaid
flowchart LR
  P["Pasajero<br/>(web o móvil)"] -->|consulta llegadas| S["Ya viene"]
  O["Operador<br/>(página de operación)"] -->|ve el estado y provoca fallos| S
  G["GPS de los buses<br/>(simulado)"] -->|envía posiciones| S
  OSM["OpenStreetMap"] -.->|rutas y paradas, extraídas antes| S
```

### Contenedores (C4 nivel 2)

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

### Caída de un worker y relevo

Cada worker de `tracking` consume una partición solo mientras tiene su lease en Redis (5 s, renovado cada 1,5 s). El nombre del consumidor es la partición, así que el siguiente dueño lee primero lo que quedó sin confirmar.

```mermaid
sequenceDiagram
  participant A as tracking A
  participant R as Redis
  participant DB as PostgreSQL
  participant B as tracking B
  participant L as live
  A->>R: lee la partición 3 con su lease
  A->>R: publica vehicles.moved
  R->>L: vehicles.moved
  Note over A: cae antes de guardar y confirmar
  Note over R: el lease vence (hasta 5 s)
  B->>R: toma el lease de la partición 3
  B->>R: lee primero lo pendiente
  B->>DB: carga la última posición guardada
  B->>R: publica otra vez (mismo id de evento)
  R->>L: evento repetido
  Note over L: lo ignora, no es más nuevo
  B->>DB: guarda solo si recordedAt es más nuevo
  B->>R: confirma (XACK)
```

El orden es publicar, guardar y confirmar. Si la caída ocurre después de guardar, la reentrega se ignora por antigua, y el evento ya se había publicado. `arrivals` y `live` también descartan lo que no es más nuevo.

### Modos de fallo

| Qué falla | Qué ve el usuario | Cómo se recupera | Qué se pierde |
|---|---|---|---|
| Un worker de `tracking` | Los buses de sus particiones se detienen unos segundos | Otro worker toma el lease. Docker reinicia el caído | Nada, mientras el stream conserve las entradas |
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

### Decisiones, costo y alternativas

| Decisión | Costo | Alternativas descartadas |
|---|---|---|
| [Redis Streams con 8 particiones](adr/0001-redis-streams-instead-of-kafka.md) | La asignación de particiones es código propio. La retención depende de la memoria | Kafka (memoria y operación), RabbitMQ (sin particiones ordenadas simples) |
| [Leases por partición](adr/0002-partition-leases.md) | Una partición se detiene cerca de 5 s tras una caída | Consumer groups simples (reparten un mismo vehículo y rompen el orden) |
| [Publicar, guardar, confirmar](adr/0003-publish-before-persist.md) | Hay duplicados. Todo consumidor debe ser idempotente | Guardar primero (pierde eventos), outbox (tabla, relé y retraso) |
| [Predecir un rango y medirlo](adr/0004-range-instead-of-minute.md) | La precisión describe la simulación, no el tráfico de Quito | Un minuto exacto, o un modelo complejo sin medición |
| [Una sola instancia de `arrivals`](adr/0005-single-arrivals-instance.md) | Las predicciones se pausan al reiniciar. Hoy no escala horizontalmente | Varias instancias (cada una aprendería de la mitad de los buses), deshacer cambios en memoria |

### Una historia de rendimiento

1. A 2 000 posiciones por segundo, `live` usaba un núcleo entero y [el p95 del retraso era 12,2 s](results.md#how-the-delay-was-reduced).
2. La primera suposición fue mala. Un parser de Redis nativo, uvloop y dejar de calcular predicciones que no se publican (commit `e487257`) [no ayudaron: 34,4 s y 13,0 s](results.md#how-the-delay-was-reduced).
3. Un perfil con clientes conectados mostró que cerca de un cuarto del trabajo de `live` era reconstruir mensajes que ya tenían el formato correcto.
4. Ahora los datos de cada evento se serializan una vez y los mensajes se arman alrededor de ese texto. [Con solo eso: 1,7 s, 8,8 s y 8,9 s](results.md#how-the-delay-was-reduced).
5. Después se quitaron los spans cuando no hay telemetría y se dejó una vuelta del bucle por lote (commit `28eb262`). Con ese código, [el p95 quedó entre 0,11 y 1,2 s en nueve corridas y en 6,6 s en una](results.md#load-test). No se aisló cuánto aportó cada cambio.

Una trampa de medición: dos corridas sobre un sistema ya en uso dieron un p95 cercano a 0,1 s. En la que se conservó el informe completo, [el servidor había cerrado los sockets y solo se había visto el 1 % de las posiciones](results.md#how-the-delay-was-reduced). Un retraso solo vale junto a las posiciones vistas y los sockets cerrados.

El final no es "resuelto". [De 10 corridas completas, 8 cumplieron los umbrales](results.md#load-test). Una falló la latencia por poco (p95 de 208 ms). Otra falló claramente: 2,2 % de errores y p95 de 2,3 s. La causa de esa variación no se encontró. 2 000 posiciones por segundo es el borde de lo que aguanta esta instalación, no una capacidad cómoda.

### Cuándo no usar esta arquitectura, y qué queda limitado

Los 48 buses simulados, con un reporte cada 2 s, son 24 posiciones por segundo. No necesitan microservicios ni particiones. Un monolito modular con PostgreSQL bastaría. Esta forma se justifica si la ingesta debe seguir en pie cuando el procesamiento cae, si hay que escalar piezas por separado, o si se quiere mostrar esos mecanismos, que es el caso aquí.

Límites:

- Datos simulados. La precisión no dice nada del tráfico real.
- Medido en un portátil, con carga uniforme y tres clientes WebSocket. No dice nada de un servidor ni de una red real.
- `live` procesa todos los eventos en un proceso. Más réplicas repartirían clientes, no ese trabajo. No se probó.
- `arrivals` no escala sin reparticionar por línea.
- La contrapresión de `ingestion` mira la cola de `tracking`, no la de `arrivals`.
- Redis, PostgreSQL y el proxy tienen una sola instancia.

## English

Ya viene shows when the next bus reaches a stop, on three Quito trunk lines (Trolebús C1 and C4, Ecovía E1). **The buses and their GPS are simulated.** Routes and stops come from OpenStreetMap. Everything runs on a laptop with Docker Compose.

### The problem and its constraints

- A passenger needs to know when the bus arrives. A wrong exact minute is worse than an honest range.
- GPS fixes arrive duplicated, late, noisy, or not at all.
- Order matters per vehicle: a bus must not move backwards.
- It all has to run on one machine. Docker had about 8 GB, shared.
- Design load target: 2,000 positions per second.

### Quality attributes

| Attribute | Goal | How it is measured | Result |
|---|---|---|---|
| Ingestion throughput | 2,000 accepted positions per second for 60 s | k6 (`node load/load.mjs`) | [About 2,000 in 9 of 10 runs; 1,946.7 in the worst](results.md#load-test) |
| Ingestion latency | p95 < 200 ms | k6, through the edge proxy | [Met in 8 of 10 (7 to 130 ms). The other two: 208 ms and 2.3 s](results.md#load-test) |
| Ingestion errors | < 1 % | k6 | [0 % in 9 of 10; 2.2 % in one](results.md#load-test) |
| Delay to the screen | No formal threshold | From the moment k6 builds a batch until the position arrives on the WebSocket | [p95 0.11 to 1.2 s in 9 of 10; 6.6 s in one](results.md#load-test) |
| Takeover after a crash | Another worker takes the partitions within 7 s | `node load/crash.mjs` | [5.9 s in the latest run](results.md#crash-test) |
| Latest position survives | Every vehicle ends at its last report | `node load/crash.mjs` | [Passed: 400 of 400 vehicles](results.md#crash-test) |
| Traceability | One position shows in a single trace across ingestion, tracking and live | `scripts/check_trace.py` | [Passed: one trace with ingestion, tracking, live and arrivals](results.md#trace) |
| Range quality | The range contains 80 % of simulated arrivals | `GET /api/arrivals/v1/accuracy` | [84 to 87 %, after 21 min of simulation. The mean error barely beats a fixed 18 km/h](results.md#accuracy-of-the-ranges) |

Two guarantees are checked by integration tests rather than figures: queued events survive a Redis restart, and dead letters can be replayed. Continuous integration is configured to reject incompatible contract changes.

### Context (C4 level 1)

```mermaid
flowchart LR
  P["Passenger<br/>(web or mobile)"] -->|asks for arrivals| S["Ya viene"]
  O["Operator<br/>(operations page)"] -->|watches health, injects faults| S
  G["Bus GPS<br/>(simulated)"] -->|sends positions| S
  OSM["OpenStreetMap"] -.->|routes and stops, extracted beforehand| S
```

### Containers (C4 level 2)

```mermaid
flowchart LR
  WEB["web and mobile"] -->|HTTP and WebSocket| EDGE["edge: Caddy"]
  SIM["simulator"] -->|positions| ING["ingestion"]
  EDGE -->|position POSTs| ING
  EDGE --> NET["network"]
  EDGE --> ARR["arrivals"]
  EDGE --> LIVE["live"]
  ING -->|positions.reported| R[("Redis Streams<br/>8 partitions per channel")]
  R --> TRK["tracking x2"]
  TRK -->|vehicles.moved| R
  R --> ARR
  ARR -->|arrivals.predicted| R
  R --> LIVE
  NET --> DB[("PostgreSQL + PostGIS<br/>one schema and role per service")]
  TRK --> DB
  ARR --> DB
  TRK -.->|lines at startup| NET
  ARR -.->|lines at startup| NET
  LIVE -.->|lines at startup| NET
  SIM -.->|lines at startup| NET
```

`edge` also serves the web app. In Compose the simulator calls `ingestion` directly. Grafana is an optional profile. More in [architecture.md](architecture.md).

### Worker crash and takeover

A `tracking` worker consumes a partition only while it holds its Redis lease (5 s, renewed every 1.5 s). The consumer is named after the partition, so the next owner first reads what was left unacknowledged.

```mermaid
sequenceDiagram
  participant A as tracking A
  participant R as Redis
  participant DB as PostgreSQL
  participant B as tracking B
  participant L as live
  A->>R: reads partition 3 under its lease
  A->>R: publishes vehicles.moved
  R->>L: vehicles.moved
  Note over A: crashes before saving and acking
  Note over R: the lease expires (up to 5 s)
  B->>R: takes the lease of partition 3
  B->>R: reads pending entries first
  B->>DB: loads the last saved position
  B->>R: publishes again (same event id)
  R->>L: repeated event
  Note over L: ignored, it is not newer
  B->>DB: saves only if recordedAt is newer
  B->>R: acknowledges (XACK)
```

The order is publish, save, acknowledge. If the crash comes after saving, the redelivery is ignored as stale, and the event had already been published. `arrivals` and `live` also drop whatever is not newer.

### Failure modes

| What fails | What the user sees | How it recovers | What is lost |
|---|---|---|---|
| One `tracking` worker | Buses of its partitions freeze for a few seconds | Another worker takes the lease. Docker restarts the dead one | Nothing, while the stream keeps the entries |
| All of `tracking`, or very slow | Buses freeze and vanish after 60 s | Above 10,000 queued positions, `ingestion` answers 503 with `Retry-After` | The simulator holds up to 2,000 reports and drops the oldest |
| `arrivals` | No new predictions and old ones expire. Buses keep moving | The process exits and reloads its state from PostgreSQL | Predictions during the pause |
| `arrivals` falling behind | Late or missing arrivals | Only when the input rate drops | Each partition keeps about 20,000 entries. Older ones are trimmed silently |
| `live` | The page says how old the data is | The client reconnects and `live` rereads the last 90 s | Nothing |
| A slow client | Its connection is closed (1013) | It reconnects and gets a full snapshot | That client's intermediate messages |
| Redis restart | Updates pause | Services reconnect on their own | Up to the last second of writes (AOF `everysec`), including positions already accepted |
| Redis full | Positions get 503 | Free or add memory | Whatever the sender cannot retry |
| PostgreSQL | Buses stop advancing | `tracking` retries the batch and `arrivals` restarts | Nothing while the stream keeps the entries |
| An event that breaks the contract | Nothing | In `tracking` and `arrivals` it goes to `<channel>.dead` and is replayed by hand. `live` skips it | Nothing in the first two |
| A valid event that makes the code fail | That partition stops | No self-recovery: the code must be fixed | If it lasts, trimming can delete events |
| `edge`, Redis or PostgreSQL (single instance) | Full or partial outage | Container restart | Accepted limit locally, see [production.md](production.md) |

### Decisions, their cost and the alternatives

| Decision | Cost | Discarded alternatives |
|---|---|---|
| [Redis Streams with 8 partitions](adr/0001-redis-streams-instead-of-kafka.md) | Partition assignment is our own code. Retention is bounded by memory | Kafka (memory and operations), RabbitMQ (no simple ordered partitions) |
| [Partition leases](adr/0002-partition-leases.md) | A partition stops for about 5 s after a crash | Plain consumer groups (they split one vehicle and break order) |
| [Publish, persist, acknowledge](adr/0003-publish-before-persist.md) | Duplicates happen. Every consumer must be idempotent | Persist first (loses events), outbox (table, relay and delay) |
| [Predict a range and measure it](adr/0004-range-instead-of-minute.md) | Accuracy describes the simulation, not Quito traffic | An exact minute, or a complex unmeasured model |
| [A single `arrivals` instance](adr/0005-single-arrivals-instance.md) | Predictions pause on restart. No horizontal scaling today | Several instances (each would learn from half the buses), undoing in-memory changes |

### A performance story

1. At 2,000 positions per second, `live` used a full core and [the p95 delay was 12.2 s](results.md#how-the-delay-was-reduced).
2. The first guess was wrong. A native Redis parser, uvloop and no more unpublished predictions (commit `e487257`) [did not help: 34.4 s and 13.0 s](results.md#how-the-delay-was-reduced).
3. A profile with clients connected showed that about a quarter of `live`'s work was rebuilding messages that already had the right format.
4. Each event's data is now serialized once, and messages are assembled around that text. [With only that: 1.7 s, 8.8 s and 8.9 s](results.md#how-the-delay-was-reduced).
5. Then spans were dropped when telemetry is off, with one event loop turn per batch (commit `28eb262`). With that code, [p95 was 0.11 to 1.2 s in nine runs and 6.6 s in one](results.md#load-test). The effect of each change was not isolated.

A measurement trap: two runs against a system already in use reported a p95 near 0.1 s. In the one whose full report was kept, [the server had closed the sockets and only 1 % of the positions had been seen](results.md#how-the-delay-was-reduced). A delay counts only next to the positions seen and the sockets closed.

The ending is not "solved". [Of 10 full runs, 8 met the thresholds](results.md#load-test). One missed latency by little (p95 208 ms). Another failed clearly: 2.2 % errors and p95 2.3 s. The cause of that variation was not found. 2,000 positions per second is the edge of what this setup takes, not a comfortable capacity.

### When not to use this architecture, and what remains limited

The 48 simulated buses, one report every 2 s, make 24 positions per second. They need neither microservices nor partitions. A modular monolith with PostgreSQL would do. This shape pays off if ingestion must stay up while processing is down, if parts must scale separately, or if the goal is to show those mechanisms, which is the case here.

Limits:

- Simulated data. Accuracy says nothing about real traffic.
- Measured on a laptop, with uniform load and three WebSocket clients. It says nothing about a server or a real network.
- `live` processes every event in one process. More replicas would split clients, not that work. This was not tried.
- `arrivals` cannot scale without repartitioning by line.
- `ingestion` backpressure watches the `tracking` queue, not the `arrivals` one.
- Redis, PostgreSQL and the proxy are single instances.
