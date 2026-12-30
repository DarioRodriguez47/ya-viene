# Insumos

## UI / mockups

Sin interfaz.

## Historias y reglas

### H-001 Saber entre qué horas llega
```gherkin
Feature: Saber entre qué horas llega
  Scenario: Saber entre qué horas llega
    Given un bus en camino
    When se mueve
    Then cada parada pendiente recibe hora mínima, esperada y máxima
```

### H-002 Confiar en la predicción
```gherkin
Feature: Confiar en la predicción
  Scenario: Confiar en la predicción
    Given llegadas ya observadas
    When consulto la precisión
    Then veo el error, el de una predicción simple y el porcentaje de aciertos del rango
```

### H-003 Ver la línea en vivo
```gherkin
Feature: Ver la línea en vivo
  Scenario: Ver la línea en vivo
    Given una línea abierta
    When un bus se mueve
    Then lo veo sin recargar y, si pierdo conexión, recupero el estado completo
```

### H-004 Vigilar el sistema
```gherkin
Feature: Vigilar el sistema
  Scenario: Vigilar el sistema
    Given el sistema en marcha
    When consulto la operación
    Then veo si fluye, la cola y qué worker atiende cada partición
```

### H-005 Provocar una caída
```gherkin
Feature: Provocar una caída
  Scenario: Provocar una caída
    Given la demostración pública
    When pido un fallo
    Then ocurre como máximo uno cada 30 segundos
```

## Contratos OpenAPI y arquitectura del BFF

Contratos: `contracts/openapi/arrivals.yaml`, `contracts/openapi/live.yaml` y `contracts/websocket/live-message.schema.json`.
