# Insumos

## UI / mockups

- Pantalla línea (`/` y `/linea/:id`): letreros para elegir línea, sentido, hilo vertical con paradas y buses, trazado real y llegadas de la parada elegida.
- Pantalla operación (`/operacion`): estado, particiones, cola, precisión y botón para tumbar un worker.
- Los bocetos y la identidad visual están en `design.md`.

## Historias y reglas

### H-001 Elegir mi línea y sentido
```gherkin
Feature: Elegir mi línea y sentido
  Scenario: Elegir mi línea y sentido
    Given la página abierta
    When elijo un letrero y hacia dónde voy
    Then veo sus paradas y buses en vivo
```

### H-002 Saber cuándo llega
```gherkin
Feature: Saber cuándo llega
  Scenario: Saber cuándo llega
    Given una línea abierta
    When elijo una parada
    Then veo entre cuántos minutos llega cada bus
```

### H-003 Entender los problemas
```gherkin
Feature: Entender los problemas
  Scenario: Entender los problemas
    Given una conexión cortada
    When pasan unos segundos
    Then la página avisa de qué hora son los datos y se reconecta sola
```

### H-004 Ver la recuperación
```gherkin
Feature: Ver la recuperación
  Scenario: Ver la recuperación
    Given la pantalla de operación
    When tumbo un worker
    Then veo qué particiones quedan sin dueño y cuánto tardan en recuperarse
```

### H-005 Usarla sin ratón
```gherkin
Feature: Usarla sin ratón
  Scenario: Usarla sin ratón
    Given un lector de pantalla o solo teclado
    When recorro la página
    Then puedo elegir línea y parada y oír las llegadas
```

## Contratos OpenAPI y arquitectura del BFF

Consume `network`, `arrivals` y `live` a través de Caddy, solo por sus contratos.
