# Design

## Context

Contratos fijos. Se desarrolla contra un servidor falso y se prueba al final con el sistema real.

## Goals / Non-Goals

**Goals:** identidad propia sacada de la calle quiteña; respuesta en segundos; cliente compartido con móvil.

**Non-Goals:** cuentas, planificar viajes con transbordo, modo oscuro.

## Decisions

### Identidad visual

En Quito el bus se reconoce por el **letrero del parabrisas**: letras condensadas enormes sobre un color plano. Y la ciudad es una franja larga de sur a norte entre montañas. De ahí salen los dos elementos: el letrero para elegir línea y un **hilo vertical**, con el norte arriba, donde los buses se mueven de verdad.

- Color: `cielo` #DCE9F2 (fondo), `nube` #FFFFFF, `asfalto` #1E2D3A (texto), `trole` #17694A, `ecovia` #B3142B, `letrero` #FFD400. El amarillo solo marca la parada elegida y su próxima llegada.
- Tipografía: Sofia Sans Extra Condensed 800 para letreros y minutos; Sofia Sans 400 y 600 para el resto. Servidas desde el propio sitio.
- Alineación a la izquierda. Esquinas rectas en letreros, como el cartón cortado; sin sombras ni degradados. No usar mayúsculas forzadas, antetítulos, puntos medios, flechas decorativas ni tarjetas iguales.
- Movimiento: solo el avance de los buses y el cambio de dueño de una partición.

```
Escritorio
+----------------------------------------------------------------+
| Ya viene        [C1 El Labrador][C4 La Colón][E1 Universidades]|
| Buses simulados sobre rutas reales                   Operación |
+--------------------+--------------------+----------------------+
| Voy al norte | sur |                    |  Villaflora          |
|  o El Labrador     |                    |  4 a 6 min           |
|  |                 |   trazado real     |  |--####-----------| |
|  o La Y      [C1]  |   de la línea      |  12 a 17 min         |
|  |                 |   con sus buses    |  |-------######----| |
|  O Villaflora      |                    |  ahora    10     20  |
+--------------------+--------------------+----------------------+
Móvil: letreros deslizables, llegadas fijas arriba y el hilo debajo.
```

La llegada se dibuja sobre una regla de 0 a 30 minutos: la barra ocupa el rango, así la incertidumbre se ve. El trazado es un SVG de la geometría real, sin mapa de fondo ni proveedor externo.

### Técnica

- React con Vite, TypeScript estricto, CSS Modules y propiedades CSS como tokens. Sin librería de componentes.
- Carpetas por funcionalidad: `features/{line,arrivals,operations}`, `shared/`. Una funcionalidad no importa de otra.
- `@yaviene/client`: tipos generados desde `/contracts` (`pnpm generate`, y CI falla si difieren), `NetworkApi`, `ArrivalsApi`, `OperationsApi` y `LineStream` (WebSocket con espera de 0,5 a 15 s y variación). El estado es una función pura `reduceLine(state, message)` con un mapa de reducers por `type`. Sin dependencias del DOM: `fetch` y `WebSocket` se inyectan.
- TanStack Query para REST; `useSyncExternalStore` para el flujo en vivo.
- Las posiciones se interpolan con `transform` entre dos eventos.
- Pruebas: vitest y Testing Library; Playwright con axe contra el servidor falso.

## Risks / Trade-offs

- [El hilo puede ser largo: 27 paradas] → en escritorio usa la altura disponible y en móvil se desplaza hasta la parada elegida.
- [El reloj del visitante puede estar mal] → los minutos se calculan con la diferencia respecto a `sentAt`.
