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

## Contratos OpenAPI y arquitectura del BFF

Sin contratos nuevos.
