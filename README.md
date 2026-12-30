# Ya viene

> **In short:** live arrival ranges for Quito trunk bus lines, built as event-driven Python services
> over Redis Streams, with a React web app and an Expo mobile app. **All bus positions are
> simulated**; only the route geometry is real (OpenStreetMap). Run
> `docker compose up --build --wait` and open <http://localhost:8080>. The rest of this file is in
> Spanish; [docs/architecture.md](docs/architecture.md), the [ADRs](docs/adr), the
> [measured results](docs/results.md) and [what would change in production](docs/production.md)
> are in English.

Ya viene le dice a un pasajero cuándo llega el próximo bus a su parada, con un rango («entre tanto y
tanto») en lugar de un minuto falsamente exacto.

**Funciona con datos simulados.** 48 buses virtuales recorren el Trolebús C1, el Trolebús C4 y la
Ecovía E1. Los recorridos y las paradas salen de OpenStreetMap (© OpenStreetMap contributors,
ODbL 1.0); las posiciones, los tiempos y la precisión medida no describen el tráfico real de Quito.

![Vista de una línea con sus llegadas](docs/images/line.png)

![Pantalla de operación](docs/images/operations.png)

Caso de estudio (problema, atributos de calidad, modos de fallo): [docs/case-study.md](docs/case-study.md).

[Arrancar](#arrancar) · [Qué probar](#qué-probar) · [Arquitectura](#arquitectura) ·
[Resultados medidos](#resultados-medidos) · [Observabilidad](#observabilidad) ·
[Comprobaciones](#comprobaciones) · [Límites](#límites)

| Parte | Con qué |
|---|---|
| Web | React 19, Vite, TanStack Query, CSS Modules |
| App móvil | React Native con Expo |
| Servicios | Python, FastAPI, arquitectura hexagonal |
| Eventos y datos | Redis Streams, PostgreSQL con PostGIS |
| Contratos | OpenAPI, AsyncAPI y JSON Schema en [contracts/](contracts) |
| Observabilidad | OpenTelemetry, Grafana, Tempo, Prometheus |
| Pruebas | pytest, Vitest, Playwright con axe, k6 |

## Arrancar

Necesitas Docker con Compose v2 y el puerto 8080 libre (o define `EDGE_PORT`). Los límites de
memoria de los contenedores suman unos 3,5 GB, sin contar Grafana.

```sh
docker compose up --build --wait
```

Abre <http://localhost:8080>.

```sh
docker compose down       # detiene y conserva los datos
docker compose down -v    # detiene y borra las colas y la base de datos
```

## Qué probar

- **Una línea:** elige una parada y mira los rangos de llegada y los buses sobre el recorrido.
- **[Operación](http://localhost:8080/operacion):** estado del flujo, cola de cada consumidor y
  dueño de cada partición.
- **«Tumbar un worker»**, en esa pantalla: mata uno de los dos procesos de seguimiento. Sus
  particiones quedan sin dueño hasta que vence el permiso (hasta 5 s), otro las toma y sigue desde
  lo que quedó sin confirmar. Admite un fallo cada 30 s.
- **Precisión medida:** en la misma pantalla, después de unos minutos. Compara lo que se predijo
  con las llegadas observadas en la simulación.

## Arquitectura

![Servicios, canales de eventos y base de datos](docs/diagrams/architecture.es.png)

Los servicios no se llaman entre sí para procesar un bus: se pasan eventos por Redis Streams. Así,
si uno se cae, los demás siguen y él retoma lo que quedó en la cola.

### De la posición de un bus a la pantalla

![Proceso en notación BPMN, con un carril por participante](docs/diagrams/process.es.png)

Los dos diagramas se editan con [draw.io](https://app.diagrams.net): los `.drawio` están en
[docs/diagrams](docs/diagrams).

Detalle de servicios y capas: [docs/architecture.md](docs/architecture.md). Lo único que comparten
front end y back end está en [contracts/](contracts).

Decisiones principales, con su costo:

| Decisión | Registro |
|---|---|
| Redis Streams en lugar de Kafka, 8 particiones por canal | [ADR 1](docs/adr/0001-redis-streams-instead-of-kafka.md) |
| Cada partición tiene un solo dueño, con un permiso que vence | [ADR 2](docs/adr/0002-partition-leases.md) |
| Publicar, guardar y confirmar, en ese orden; consumidores idempotentes | [ADR 3](docs/adr/0003-publish-before-persist.md) |
| Predecir un rango y medir cuánto acierta | [ADR 4](docs/adr/0004-range-instead-of-minute.md) |
| Una sola instancia de `arrivals` | [ADR 5](docs/adr/0005-single-arrivals-instance.md) |

**48 buses no necesitan microservicios.** Son unas 24 posiciones por segundo. Con un solo equipo y
sin necesidad de escalar o desplegar las partes por separado, bastaría un monolito modular: un
proceso, los mismos dominios como módulos y una base de datos. Aquí están separados para mostrar y
probar el reparto de particiones, la recuperación ante caídas y los contratos entre servicios, y eso
se paga en operación.

## Resultados medidos

Obtenidos en una sola máquina, con todo (generador de carga incluido) compartiéndola. Método y
todas las corridas en [docs/results.md](docs/results.md).

- Fecha: 2026-12-29 (hora local)
- Máquina: Intel Core i9-13900H (20 CPU lógicas), 15,7 GiB de RAM, Windows 11; Docker 28.3.0 con
  20 CPU y 7,6 GiB
- Commit: `28eb262`

**Carga de 2 000 posiciones por segundo** (`node load/load.mjs`), diez corridas completas: **8
cumplieron los tres umbrales, una falló la latencia por poco y otra falló claramente. No se
encontró la causa.** Es el borde de lo que aguanta este montaje, no una capacidad holgada.

| Medida | Nueve corridas (8 buenas y la que falló por poco) | La que falló claramente |
|---|---|---|
| Posiciones aceptadas por segundo | unas 2 000 | 1 946,7 |
| Peticiones fallidas (umbral: menos de 1 %) | 0 % | 2,189 % |
| Latencia de ingesta, p95 (umbral: menos de 200 ms) | de 7 a 208 ms | 2,3 s |
| De la posición al WebSocket, p95 (sin umbral) | de 0,11 a 1,2 s | 6,6 s |

**Caída de un worker de seguimiento** (`node load/crash.mjs`, una corrida): superada. Las
particiones del worker caído tuvieron nuevo dueño a los 5,9 s y los 400 vehículos quedaron en su
última posición informada.

## Observabilidad

```sh
docker compose --env-file infra/observability.env up --build --wait
python scripts/check_trace.py   # Python 3.12 o superior, sin dependencias
```

Añade Grafana en <http://localhost:3300/d/yaviene>, accesible solo desde tu máquina. El script envía
una posición y comprueba que una misma traza pasa por `ingestion`, `tracking` y `live`. Para detener
también Grafana: `docker compose --env-file infra/observability.env down`.

![Tablero de Grafana](docs/images/dashboard.png)

![Traza de una posición](docs/images/trace.png)

## Eventos apartados

Un evento que no cumple su contrato se aparta en `<canal>.dead` en lugar de bloquear la partición.
Después de corregir la causa se puede listar y reenviar:

```sh
docker compose exec live python -m yaviene_platform.dead_letters list positions.reported
docker compose exec live python -m yaviene_platform.dead_letters replay positions.reported
```

Canales: `positions.reported`, `vehicles.moved`, `arrivals.predicted`. `--help` explica los códigos
de salida. Las colas sobreviven a un reinicio de Redis (AOF); puede perderse el último segundo de
escrituras.

## Pruebas de carga y de caída

Necesitan Docker y Node 22. Levantan su propio entorno, sin simulador, en el puerto 8082.

```sh
node load/load.mjs     # carga: unos 3 minutos
node load/crash.mjs    # caída: menos de un minuto
docker compose -p yaviene-load down -v
```

Ambas terminan con código distinto de cero si fallan.

## Comprobaciones

Necesitan [uv](https://docs.astral.sh/uv/), Node 22.12 o superior, pnpm 10 y, para las de
integración, Docker.

```sh
cd backend && uv sync && cd ..
cd frontend && pnpm install --frozen-lockfile && cd ..
node scripts/checks.mjs lint
node scripts/checks.mjs types
node scripts/checks.mjs unit
node scripts/checks.mjs integration
```

Más en [CONTRIBUTING.md](CONTRIBUTING.md).

## App móvil

Expo, con paradas guardadas, paradas cercanas y último estado sin conexión. Cómo ejecutarla:
[frontend/apps/mobile/README.md](frontend/apps/mobile/README.md).

![App móvil, exportada a web](docs/images/mobile.png)

## Límites

- Una sola instancia de Redis, de PostgreSQL y de `arrivals`. Si caen, esa parte se detiene.
- La app móvil **nunca se ha probado en un teléfono ni en un emulador**; solo su exportación web,
  contra el back end real.
- Los flujos de CI (`.github/workflows`) **nunca se han ejecutado**: el repositorio no tiene remoto.
- Las pruebas de carga y de caída solo se han ejecutado en Windows.
- 2 000 posiciones por segundo no están garantizadas: 2 de 10 corridas no cumplieron los umbrales y
  no se sabe por qué. La cola de `arrivals` llegó a entre 992 y 56 468 movimientos según la corrida,
  y el p95 hasta el WebSocket a entre 0,11 y 6,6 s.
- Es una demo local: credenciales por defecto, sin TLS y con la provocación de fallos activada. No
  la expongas a una red que no controles. Qué habría que cambiar:
  [docs/production.md](docs/production.md).

## Licencia

Código bajo [MIT](LICENSE). Datos del mapa bajo ODbL 1.0.
