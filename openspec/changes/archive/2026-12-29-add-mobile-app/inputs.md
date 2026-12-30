# Insumos

## UI / mockups

- Mis paradas: paradas guardadas con su próximo rango.
- Cerca: paradas por distancia.
- Parada: llegadas en regla de tiempo y botón guardar.
- Identidad y componentes de `add-web-app/design.md`.

## Historias y reglas

### H-001 Guardar mis paradas
```gherkin
Feature: Guardar mis paradas
  Scenario: Guardar mis paradas
    Given una parada abierta
    When la guardo
    Then aparece al abrir la app con su próximo bus
```

### H-002 Consultar sin señal
```gherkin
Feature: Consultar sin señal
  Scenario: Consultar sin señal
    Given datos ya recibidos
    When abro la app sin conexión
    Then veo los últimos datos y de qué hora son
```

### H-003 Encontrar mi parada
```gherkin
Feature: Encontrar mi parada
  Scenario: Encontrar mi parada
    Given permiso de ubicación
    When abro Cerca
    Then veo las paradas próximas; sin permiso puedo elegirlas por línea
```

## Contratos OpenAPI y arquitectura del BFF

Consume los mismos contratos mediante `@yaviene/client`.
