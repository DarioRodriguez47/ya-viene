# Insumos

## UI / mockups

Sin interfaz.

## Historias y reglas

### H-001 Consultar las líneas
```gherkin
Feature: Consultar las líneas
  Scenario: Consultar las líneas
    Given que la red está cargada
    When pido las líneas
    Then recibo Trolebús C1, Trolebús C4 y Ecovía E1 con sus terminales
```

### H-002 Ver el recorrido de una línea
```gherkin
Feature: Ver el recorrido de una línea
  Scenario: Ver el recorrido de una línea
    Given una línea existente
    When pido su detalle
    Then recibo trazado y paradas ordenadas en ambos sentidos
```

### H-003 Encontrar paradas cercanas
```gherkin
Feature: Encontrar paradas cercanas
  Scenario: Encontrar paradas cercanas
    Given mi ubicación en Quito
    When pido paradas cercanas
    Then recibo las más próximas con su distancia
```

### H-004 Continuar tras un fallo
```gherkin
Feature: Continuar tras un fallo
  Scenario: Continuar tras un fallo
    Given un consumidor que cae con eventos sin confirmar
    When otro toma su partición
    Then procesa primero los pendientes y en orden
```

## Contratos OpenAPI y arquitectura del BFF

Contratos: `contracts/openapi/network.yaml`, `contracts/asyncapi.yaml` y `contracts/events/`. Arquitectura: `docs/architecture.md`.
