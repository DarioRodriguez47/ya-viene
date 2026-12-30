# Design

## Context

La web ya funciona con datos en vivo, pruebas y accesibilidad. Cambia su presentación; la lógica (`selection`, `threadLayout`, `projection`, `recovery`, `useLineStream`) se conserva.

## Goals / Non-Goals

**Goals:** fidelidad a `mockups/`; un lenguaje único para todos los estados.

**Non-Goals:** contratos, backend, app móvil, modo oscuro, funciones nuevas.

## Decisions

### Tokens

| Token | Valor | Uso |
|---|---|---|
| `papel` | #F5F5F2 | fondo |
| `blanco` | #FFFFFF | superficies |
| `papel-hondo` | #EFEFEB | fondo del trazado |
| `tinta` | #111315 | texto, bordes fuertes, buses |
| `tinta-suave` | #3F493F | texto secundario |
| `borde` | #C6C6C9 | divisiones finas |
| `llegada` | #FED01B | solo la próxima llegada real y la parada elegida |
| `trole` / `trole-claro` | #15803D / #DAE6D7 | C1 y C4 |
| `ecovia` / `ecovia-claro` | #B3142B / #F6DFE1 | E1 |

- Lexend 700 y 800 para títulos y minutos; Open Sans 500, 600 y 700 para el resto; Fira Code 600 para identificadores y números de tablas. Con `@fontsource`, desde el propio sitio.
- Radio de 8 px. Bordes de 2 px en `tinta` para lo activo y entre zonas; de 1 px en `borde` para el resto. Sin sombras ni degradados.
- CSS Modules y propiedades CSS, como hoy. Sin Tailwind ni Material Symbols: las dos flechas son SVG propios.

### Pantalla de línea

- Escritorio (desde 1100 px): tres columnas, llegadas, recorrido y trazado, a la altura de la ventana. El recorrido se desplaza dentro de su columna.
- Tableta (700 a 1099 px): llegadas a todo el ancho; debajo, recorrido y trazado en dos columnas.
- Móvil: el orden del mockup. Al desplazarse, el bloque de la próxima llegada queda fijo arriba.
- Minutos con `clamp()` según el ancho de su bloque (container query): hasta 120 px y sin cortar "12 a 17 min".
- Cada línea muestra código, sistema y destino del sentido elegido ("Hacia El Recreo"). La activa lleva borde de 2 px y fondo claro de su color.
- El recorrido, el trazado y el fondo activo usan el color del sistema: verde Trolebús, rojo Ecovía.
- Bus: silueta con punta, en `tinta`, con el código. Apunta arriba hacia el norte y abajo hacia el sur, en la lista y en el trazado.
- Trazado con la geometría real. La etiqueta va al lado con más sitio y se parte en dos líneas si hace falta.

### Estados del bloque de llegadas

| Estado | Bloque | Texto grande |
|---|---|---|
| Sin parada | blanco | Elige tu parada |
| Buscando | blanco | Buscando buses |
| Con llegada | amarillo | 4 a 6 min |
| En la parada | amarillo, barra desde 0 | Llegando |
| Sin buses | blanco, con botón al otro sentido | Ningún bus en camino |
| Sin conexión, con datos | franja `tinta` encima; el amarillo pasa a blanco con borde | el último rango, con su hora |
| Sin conexión, sin datos | franja `tinta` | Sin conexión |

Los errores de carga y la línea inexistente usan el mismo bloque blanco con su botón. Los textos largos actuales se conservan debajo del texto grande.

### Pantalla de operación

- Franja `tinta` con el estado. Cuadrado lleno: Fluyendo. Medio lleno: Con retraso. Vacío: Detenido. Con el servidor caído dice "El servidor no responde" y la hora de los datos.
- Símbolo por worker según su orden de aparición: círculo lleno, cuadrado vacío, triángulo, rombo; se conserva mientras la página esté abierta. Al símbolo siempre lo acompaña el identificador.
- Estado de cada partición con palabras: "Normal", "Sin dueño", "Afectada".
- El recuadro bajo el botón muestra: sin caídas, midiendo, recuperado, espera, desactivado o error.
- Tablas del mockup; en móvil, la precisión se apila por antelación. Los ceros se muestran como "0", no "00".

### Accesibilidad

Se conservan roles, etiquetas y textos anunciados. Los `radio`, el `select` y el orden de foco no cambian. En móvil el orden visual es el del DOM. La cabecera fija deja sitio al elemento enfocado (`scroll-padding`).

## Risks / Trade-offs

- [La web y la app móvil dejarán de parecerse] → la app conserva su identidad hasta que una persona apruebe su propio cambio.
- [Tres familias tipográficas pesan más que dos] → solo el subconjunto latino y los pesos usados.
- [Un bloque fijo tapa parte de una pantalla baja o con texto grande] → deja de ser fijo si la ventana mide menos de 600 px de alto o el bloque ocuparía más de un tercio.

### Detalles pedidos después de la primera vista

- **Sin parada elegida:** título «Elige tu parada» y debajo la vista general de la línea: «N buses hacia el norte», «Dónde está cada bus» y una fila por bus, de norte a sur, con el símbolo del bus y «Entre X y Z» o «En X». Es texto, no botones: la parada se elige en el selector o en el recorrido. Sin buses: «Ningún bus en este sentido».
- **Bus sin predicción:** si un bus del sentido elegido todavía no pasa la parada y no hay llegadas para ella, el bloque dice «Calculando la llegada». «Ningún bus en camino» queda para cuando no hay ninguno.
- **Pestaña:** `C1 · La Alameda | Ya viene`, `C1 hacia el norte | Ya viene`, `Operación | Ya viene`. Icono SVG propio: el bus en `tinta` sobre `llegada`.
