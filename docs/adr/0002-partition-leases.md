# 2. Permisos de partición para los workers de tracking

**Decisión.** Un worker consume una partición solo mientras tiene un permiso (lease) en Redis (`SET NX PX`, 5 s, renovado cada 1,5 s). El nombre del consumidor es la partición, no el worker, así que el siguiente dueño lee primero las entradas que su antecesor dejó sin confirmar.

**Por qué.** Los consumer groups simples reparten los eventos de un mismo vehículo entre distintos workers y rompen el orden.

**Costo.** Una caída detiene una partición hasta unos 5 s. Un worker pausado puede seguir escribiendo después de que venza su permiso; el almacenamiento solo acepta un `recordedAt` más nuevo, así que una escritura tardía no puede hacer retroceder un bus.
