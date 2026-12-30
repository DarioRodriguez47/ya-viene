# Insumos

## UI / mockups

La persona pidió por chat un mapa detrás de la ruta («una imagen del mapa que se va a tocar y encima de él la ruta estaría bien por el momento») y luego «zoom a las paradas». Muestra de la vista completa, hecha sobre el sistema real: `mockups/mapa-escritorio.png` y `mockups/mapa-movil.png`. La vista de cerca no tiene muestra; se define en `design.md`.

## Historias y reglas

### H-001 Ubicar mi ruta en la ciudad
```gherkin
Feature: Ubicar mi ruta en la ciudad
  Scenario: Ubicar mi ruta en la ciudad
    Given una línea elegida
    When miro el trazado
    Then veo las calles de Quito debajo de la ruta, las paradas y los buses
```

### H-002 Acercarme a una parada
```gherkin
Feature: Acercarme a una parada
  Scenario: Acercarme a una parada
    Given el trazado de una línea
    When elijo una parada
    Then el mapa se acerca a ella y veo las calles de alrededor y los buses en movimiento
```

## Contratos OpenAPI y arquitectura del backend

Sin contratos nuevos. El fondo es un archivo estático de la web.
