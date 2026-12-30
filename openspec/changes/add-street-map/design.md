# Design

## Context

`RouteMap` proyecta en plano, norte arriba, con la misma escala en ambos ejes. Una imagen con esa proyección calza con solo colocar dos esquinas.

## Goals / Non-Goals

**Goals:** ubicar la línea en la ciudad y ver de cerca una parada, sin claves, servicios externos ni dependencias.

**Non-Goals:** Google Maps, teselas, nombres de calles, girar el mapa, app móvil.

## Decisions

### Datos

- **SVG propio en vez de Google Maps o MapLibre.** Google pide clave y facturación, y ambos cargarían datos de otro origen, que `web-design` prohíbe.
- **Zona:** longitud -78,63 a -78,41; latitud -0,37 a -0,12. El generador escribe estos límites en `src/features/line/streetBounds.json` y la web los lee de ahí.
- **Contenido:** vías de `motorway` a `tertiary`, parques con nombre y agua en toda la zona; calles menores solo a 1 km de las rutas. En la muestra pesaron 73 KB y 58 KB comprimidos.
- **Dos archivos:** el fondo general se pide siempre; el de calles menores, al acercarse por primera vez.
- **Extracto:** en `data/source/`, reducido a las etiquetas y la geometría que se usan, con fecha y licencia ODbL. La consulta de Overpass queda escrita en el generador; las pruebas no usan red.
- **Colores:** neutros, como en la muestra, para que destaquen la ruta y el amarillo de la llegada. Las etiquetas llevan borde blanco.

### Vista

- El zoom cambia el `viewBox`; el fondo es otro SVG, debajo. Mientras la vista se mueve, el fondo ya pintado se desplaza y escala como una sola imagen, y se vuelve a pintar al detenerse: repintar las calles en cada cuadro era demasiado lento. Buses, paradas, textos y grosor de la ruta conservan su tamaño en pantalla.
- La vista (centro y zoom) es una función pura aparte, con límites: de la línea completa a unos 600 m de ancho, siempre dentro de la zona.
- Al abrir la página se ve la línea completa, aunque la dirección ya traiga una parada.
- Elegir una parada muestra alrededor de 1,5 km de ancho. Si la persona mueve el mapa, no se vuelve a centrar hasta que elija otra parada.
- Al cambiar de línea o de sentido se vuelve a la línea completa.
- De cerca se escriben los nombres de las paradas visibles; si dos se tapan, queda la más cercana a la elegida.
- Controles: `+`, `−` y «Ver toda la línea», de 44 px como mínimo. Con el foco en el mapa: flechas, `+`, `−` y `0`.
- Puntero: arrastrar, pellizcar y rueda, con o sin Ctrl (pedido el 2026-12-29 al probarlo). Con la línea completa, un dedo y la rueda hacia abajo sin Ctrl desplazan la página; de cerca mueven o alejan el mapa. En celular el panel mide como máximo el 70 % del alto, para que siempre quede página que tocar.

## Risks / Trade-offs

- [Las calles cambian con el tiempo] → se renueva el extracto y se vuelve a generar.
- [Redibujar muchas calles al mover el mapa] → son imágenes, no nodos del DOM; se mide con CPU reducida 4 veces.
- [La simplificación se nota de cerca] → tolerancia máxima de 6 m.
