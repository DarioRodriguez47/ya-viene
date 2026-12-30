# Design

## Context

Repositorio nuevo. Los contratos ya existen en `/contracts` y mandan sobre el código. Python 3.13 en contenedores; en la máquina de desarrollo hay 3.14.

## Goals / Non-Goals

**Goals:** que los cambios 2, 3 y 4 puedan empezar en paralelo; que las garantías de entrega se prueben contra Redis real.

**Non-Goals:** publicar en la nube; editar la red desde una interfaz.

## Decisions

**Monorepo con dos espacios de trabajo.** `backend/` es un workspace de `uv` (`libs/platform`, `services/*`) con un solo lock. `frontend/` es un workspace de `pnpm`. Comparten solo `/contracts`.

**Librería `yaviene_platform` pequeña.** Módulos: `contracts` (modelos pydantic con alias camelCase, sobre y deterministas `event_id`), `partitions` (`partition_of(key)` con crc32 % 8), `publisher` (`EventPublisher.publish(channel, events)` en un solo pipeline con MAXLEN aproximado), `leases` (`PartitionLeases`), `consumer` (`PartitionedConsumer(group, channel, handler)`), `migrations` (archivos SQL numerados y bloqueo consultivo), `network_client` (carga las líneas al arrancar, con reintento), `http` (excepción `Problem` y su traducción), `telemetry` (OpenTelemetry, inactivo sin endpoint) y `clock`.

**Contrato del consumidor.** `BatchHandler.handle(events: Sequence[Event]) -> None`. El consumidor lee hasta 100 eventos de una partición, valida, manda los inválidos a `<canal>.dead`, llama al handler y confirma el lote. Al ganar una partición lee primero con id `0` (pendientes) y luego con `>`. Una excepción reintenta el lote de 0,2 s a 5 s. Las liberaciones y renovaciones de lease comparan el valor en Lua.

**Pruebas de contrato.** Cada modelo pydantic genera un ejemplo que se valida contra su JSON Schema, y los ejemplos inválidos deben fallar en ambos. Las respuestas HTTP se validan contra el OpenAPI.

**Datos.** `data/build_network.py` toma `data/source/osm-quito-lines.json` y crea `data/network.json`. Une los tramos orientándolos, recorta el trazado entre la primera y la última parada, elimina paradas a más de 60 m o sin nombre, proyecta cada una y las ordena por progreso. Relaciones: trole-c1 norte 12113848 y sur 12113850 (termina en El Recreo); trole-c4 norte 85965 y sur 2006760; ecovia-e1 norte 12110365 y sur 12110323. El orden de paradas de OSM no es fiable, por eso se usa el progreso.

**PostGIS.** `network` guarda geometrías y responde paradas cercanas con `ST_DWithin` sobre `geography` e índice GiST. La carga es idempotente al arrancar.

**Una base, un esquema y un rol por servicio.** Separa la propiedad sin pagar varias instancias. Alternativa descartada: una instancia por servicio, por memoria.

**Checks.** `node scripts/checks.mjs lint|types|unit` ejecuta los de backend y frontend que existan: ruff, import-linter, mypy estricto, pytest, eslint, tsc y vitest. Las pruebas con contenedores llevan la marca `integration` y corren en CI y al cerrar cada cambio.

## Risks / Trade-offs

- [Los leases propios pueden tener errores sutiles] → pruebas de caída contra Redis real y ADR 2.
- [OSM puede tener paradas mal puestas] → el script falla si una línea queda con menos de 15 paradas o con huecos de más de 150 m.
