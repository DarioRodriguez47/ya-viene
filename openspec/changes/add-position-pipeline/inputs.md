# Insumos

## UI / mockups

Sin interfaz.

## Historias y reglas

### H-001 Reportar posiciones
```gherkin
Feature: Reportar posiciones
  Scenario: Reportar posiciones
    Given un bus con clave válida
    When envía un lote de posiciones
    Then se aceptan las válidas y se listan las inválidas
```

### H-002 Proteger el sistema saturado
```gherkin
Feature: Proteger el sistema saturado
  Scenario: Proteger el sistema saturado
    Given una cola por encima del límite
    When un bus envía posiciones
    Then se le pide reintentar más tarde
```

### H-003 Seguir un bus sin saltos
```gherkin
Feature: Seguir un bus sin saltos
  Scenario: Seguir un bus sin saltos
    Given posiciones duplicadas, tardías y con ruido
    When se procesan
    Then el bus nunca retrocede dentro de un viaje
```

### H-004 Demostrar sin GPS real
```gherkin
Feature: Demostrar sin GPS real
  Scenario: Demostrar sin GPS real
    Given que no hay datos públicos en vivo
    When arranca el simulador
    Then circulan buses por las tres líneas con errores de señal realistas
```

### H-005 Provocar una caída
```gherkin
Feature: Provocar una caída
  Scenario: Provocar una caída
    Given los fallos habilitados
    When se solicita un fallo
    Then un solo worker termina de golpe y otro continúa su trabajo
```

## Contratos OpenAPI y arquitectura del BFF

Contratos: `contracts/openapi/ingestion.yaml`, `position-reported` y `vehicle-moved`.
