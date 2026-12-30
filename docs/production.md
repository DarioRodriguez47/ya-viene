# Qué cambiaría en producción

Ya viene **no se ha desplegado**. Corre en una sola máquina con Docker Compose. Esta página separa lo
que existe de lo que habría que hacer; nada de esto último está implementado ni probado.

## Redis

**Hoy:** una instancia, con AOF `everysec` y un volumen; `noeviction`, `maxmemory` de 768 MB y un
límite de 1 GB en el contenedor. Cuando se llena rechaza las escrituras e `ingestion` responde 503.

**Hace falta:**

- Replicación con conmutación automática: hoy perderlo detiene todo el flujo. La replicación de Redis
  es asíncrona, así que una conmutación puede perder escrituras recientes y permisos (lease) de
  partición. La base de datos de `tracking` ya rechaza posiciones más viejas que la guardada.
- No des por hecho que Redis Cluster funcione tal cual: leer una partición usa la clave del permiso y
  la del stream en un mismo script, y apartar un evento o reenviarlo escribe en dos streams en una
  sola transacción. Cluster exige que esas claves compartan slot, y los nombres actuales no lo
  garantizan.
- Autenticación y TLS. Hoy no hay contraseña y solo se puede acceder dentro de la red de Compose.

### Retención y memoria

**Hoy:** cada stream se recorta a unas 20 000 entradas, en 8 particiones de 3 canales, más los
streams de eventos apartados. El peor caso con los tres canales llenos se **estima** en unos 450 MB.
`ingestion` rechaza lotes cuando la cola de `tracking` supera 10 000.

**Hace falta:** elegir la retención según el tiempo de recuperación y no según la cantidad. Por
cálculo, a 2 000 posiciones por segundo repartidas por igual, 20 000 entradas por partición son 80 s
de historia: un consumidor detenido más tiempo pierde eventos. Más retención necesita más memoria, o
pasar a Kafka ([ADR 1](adr/0001-redis-streams-instead-of-kafka.md)).

## PostgreSQL

**Hoy:** una instancia; un esquema y un rol por servicio; cada servicio aplica sus migraciones al
arrancar. `arrivals` borra las predicciones de más de 24 horas.

**Hace falta:**

- Una réplica con conmutación automática, o un servicio gestionado.
- Migraciones compatibles con la versión anterior, para actualizar sin parar.

## Copias de seguridad

**Hoy:** ninguna. Los volúmenes son la única copia.

**Hace falta:** copias de PostgreSQL con recuperación a un punto en el tiempo, y simulacros de
restauración. Lo que `arrivals` ha aprendido (tiempos por tramo y calibración) requiere tiempo de
operación para reconstruirse; las colas de Redis pierden su valor en minutos.

## Autenticación de dispositivos

**Hoy:** una sola clave compartida (`X-Device-Key`) con un valor público por defecto. Quien la tenga
puede informar la posición de cualquier vehículo.

**Hace falta:** una clave o certificado por dispositivo, ligado a su `vehicleId`, con revocación y
rotación. Una clave filtrada afecta entonces a un bus, no a la flota.

## Acceso público

**Hoy:** Caddy sirve HTTP sin cifrar en todas las interfaces de la máquina. La API de lectura, el
WebSocket y el estado del flujo no requieren autenticación y no tienen límite de peticiones. Un
cliente WebSocket lento se desconecta.

**Hace falta:** TLS (una compilación de publicación de la app móvil ya exige `https://`), límites de
peticiones y de conexiones, y acceso restringido a la pantalla y los endpoints de operación.

## Secretos

**Hoy:** contraseñas y clave de dispositivo por defecto en `compose.yaml`, sustituibles con `.env`.
Las contraseñas de PostgreSQL solo se aplican cuando se crea el volumen.

**Hace falta:** un gestor de secretos, sin valores por defecto, con rotación.

## Provocación de fallos

**Hoy:** activada por defecto (`FAULTS_ENABLED=true`), sin autenticación; solo la limita una espera
de 30 s entre fallos.

**Hace falta:** desactivarla con `FAULTS_ENABLED=false`. El endpoint responde entonces 403 y
`tracking` deja de escuchar esas órdenes.

## Escalado

| Servicio | Hoy | Para crecer |
|---|---|---|
| `ingestion` | 1 réplica, sin estado propio | Más réplicas detrás de un balanceador de carga |
| `tracking` | 2 réplicas que comparten 8 particiones | Hasta 8 son útiles; más requiere más particiones |
| `arrivals` | 1 instancia ([ADR 5](adr/0005-single-arrivals-instance.md)) | Particionar `vehicles.moved` por línea; con 3 líneas, hasta 3 instancias útiles |
| `live` | 1 instancia | Más réplicas reparten los clientes, pero cada una lee todos los eventos; repartir ese trabajo implica dividir por línea |

Cambiar el número de particiones o su clave requiere vaciar o migrar las colas, para mantener el
orden por vehículo.

## Alertas y observabilidad

**Hoy:** trazas, métricas y un tablero opcionales en un único contenedor de demo, muestreando el
100 %, sin datos persistentes configurados y con Grafana abierto como administrador solo para la
máquina local. **No hay alertas.**

**Hace falta:** un backend de telemetría persistente, menor muestreo y alertas al menos sobre:

- la cola de cada consumidor y el retraso hasta `live`;
- respuestas 503 de `ingestion`;
- eventos en los streams `.dead`;
- particiones sin dueño y reinicios de procesos;
- memoria de Redis.

## Eventos que fallan

**Hoy:** un evento que no cumple su contrato se aparta y se puede reenviar. Un lote que cumple el
contrato pero falla siempre al procesarse se reintenta sin límite y bloquea su partición.

**Hace falta:** alertas sobre los reintentos, y una regla para decidir cuándo apartar ese lote.

## Entrega

**Hoy:** las imágenes se construyen en local. Los flujos de CI existen pero nunca se han ejecutado, y
ninguno publica imágenes ni despliega.

**Hace falta:** ejecutar la CI, publicar imágenes versionadas y desplegar con una forma de volver
atrás.
