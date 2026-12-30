# Insumos

## UI / mockups

Entregados por la persona (Stitch), copiados en `mockups/` como imagen y HTML:

- `linea-escritorio` y `linea-movil`: pantalla de línea.
- `operacion-escritorio` y `operacion-movil`: pantalla de operación.

Los mockups muestran solo el caso normal. La persona pidió por chat ajustar el diseño y aplicar mejoras; los estados que faltan y los ajustes se definen en `design.md`. El HTML es referencia visual: no se copia.

## Historias y reglas

### H-001 Ver mi bus de un vistazo
```gherkin
Feature: Ver mi bus de un vistazo
  Scenario: Ver mi bus de un vistazo
    Given una parada elegida
    When miro la pantalla de línea
    Then lo más grande es entre cuántos minutos llega el próximo bus
```

### H-002 Encontrar mi parada y mis buses
```gherkin
Feature: Encontrar mi parada y mis buses
  Scenario: Encontrar mi parada y mis buses
    Given una línea y un sentido elegidos
    When miro el recorrido y el trazado
    Then distingo mi parada y hacia dónde va cada bus sin depender del color
```

### H-003 Entender cada estado
```gherkin
Feature: Entender cada estado
  Scenario: Entender cada estado
    Given que no hay llegada, conexión o respuesta
    When miro la pantalla
    Then el mismo lugar donde estaría la llegada me dice qué pasa y qué puedo hacer
```

### H-004 Leer la operación
```gherkin
Feature: Leer la operación
  Scenario: Leer la operación
    Given la pantalla de operación
    When un worker se cae
    Then distingo qué particiones tiene cada worker, cuáles están afectadas y cuánto tardó la recuperación
```

### H-005 Usarla en cualquier pantalla
```gherkin
Feature: Usarla en cualquier pantalla
  Scenario: Usarla en cualquier pantalla
    Given un ancho de 320 a 1920 px o el texto al 200 %
    When uso la página
    Then nada se corta ni obliga a desplazarse de lado
```

## Contratos OpenAPI y arquitectura del backend

Sin contratos nuevos. Consume los mismos datos que `add-web-app`.
