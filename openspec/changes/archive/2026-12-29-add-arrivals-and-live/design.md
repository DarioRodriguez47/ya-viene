# Design

## Context

Consume `vehicles.moved`. Ver ADR 3 y 4. Contratos fijos: puede avanzar en paralelo a las posiciones usando eventos de prueba.

## Goals / Non-Goals

**Goals:** rangos calibrados y medidos; clientes que se recuperan sin lógica especial.

**Non-Goals:** redes neuronales; clima o tráfico externo; histórico de más de un día.

## Decisions

**Modelo por tramos.** Un tramo va de una parada a la siguiente en un sentido. Al cruzar una parada se interpola la hora de paso entre dos posiciones. La duración entre dos pasos consecutivos actualiza media y varianza con peso exponencial 0,2. Valor inicial: 18 km/h y variación del 35 %. La espera suma la fracción restante del tramo actual y los tramos siguientes; las varianzas también se suman. Si un bus salta varias paradas entre dos posiciones, el tiempo se interpola por progreso.

**Calibración.** El rango es esperado ± 1,28 σ × `k` del horizonte. Con cada llegada observada, `k` sube si quedó fuera y baja si quedó dentro, en proporción 0,8 a 0,2, con límites de 0,5 a 4. Es control de cuantiles en línea: corrige el supuesto falso de que los tramos son independientes.

**Medición.** Por viaje, parada y horizonte (0-3, 3-10, 10-30 minutos) se guarda solo la primera predicción, con clave única. Al observar la llegada se completa la fila. Los eventos repetidos no cambian nada. Se borran las filas de más de 24 h.

**Frecuencia.** Se publica al cruzar una parada o cada 5 s por vehículo.

**Orden de guardado.** Publicar, luego una transacción con estado del vehículo, tramos y observaciones, luego confirmar.

**`live` reconstruye su estado.** Al arrancar lee los últimos 90 s de los streams con XRANGE y sigue con XREAD, sin grupo, porque cada réplica necesita todo. El hub tiene una cola de 100 mensajes por cliente.

**Operación.** `lag` y `pending` salen de XINFO GROUPS; los dueños, de las claves de lease. El límite de fallos usa SET NX EX 30.

## Risks / Trade-offs

- [Los primeros minutos predicen con valores iniciales] → la API muestra cuántas llegadas respaldan la medición.
- [Medir contra una simulación favorece al modelo] → se publica junto a una referencia simple y se declara.
