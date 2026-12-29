# Insumos

## UI / mockups

Tablero de Grafana con el recorrido de un evento.

## Historias y reglas

### H-001 Seguir un evento
```gherkin
Feature: Seguir un evento
  Scenario: Seguir un evento
    Given la observabilidad activa
    When busco una posición
    Then veo su paso por todos los servicios en una sola traza
```

### H-002 Conocer el límite
```gherkin
Feature: Conocer el límite
  Scenario: Conocer el límite
    Given el sistema levantado
    When ejecuto la prueba de carga
    Then obtengo rendimiento y latencias medidas
```

### H-003 Evaluar el proyecto rápido
```gherkin
Feature: Evaluar el proyecto rápido
  Scenario: Evaluar el proyecto rápido
    Given alguien que llega al repositorio
    When lee el README
    Then lo levanta con un comando y entiende las decisiones
```

### H-004 Operar sin perder datos
```gherkin
Feature: Operar sin perder datos
  Scenario: Reinicio y eventos apartados
    Given eventos pendientes y eventos apartados por error
    When Redis se reinicia o corrijo la causa del error
    Then los pendientes se procesan y puedo reenviar los apartados
```

### H-005 Cambiar contratos sin romper
```gherkin
Feature: Cambiar contratos sin romper
  Scenario: Cambio incompatible
    Given un contrato publicado
    When alguien quita un campo obligatorio
    Then la integración continua rechaza el cambio
```

### H-006 Evaluar el criterio de arquitectura
```gherkin
Feature: Evaluar el criterio de arquitectura
  Scenario: Lectura de un entrevistador
    Given un entrevistador con cinco minutos
    When abre el caso de estudio
    Then entiende el problema, las decisiones, sus costos y la evidencia medida
```

## Contratos OpenAPI y arquitectura del BFF

Sin contratos nuevos.
