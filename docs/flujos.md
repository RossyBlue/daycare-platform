# Flujogramas de los procesos implementados

## Cierre mensual y split billing (RF03, RF05, RNF02)
```mermaid
flowchart TD
  A[POST /billing/run periodo] --> B{¿Periodo ya facturado?}
  B -- sí --> X[409 Conflicto]
  B -- no --> C[Cargar reglas vigentes del periodo]
  C --> D[Sumar horas de asistencia por niño]
  D --> E[Para cada inscripción vigente]
  E --> F[Calcular tramo y copago]
  F --> G[Aporte estatal = tarifa centro − copago]
  G --> H[Insertar factura]
  H --> I{¿Falla?}
  I -- sí --> R[ROLLBACK: ninguna factura ni bitácora]
  I -- no --> J{¿Más niños?}
  J -- sí --> E
  J -- no --> K[Registrar bitácora y COMMIT]
```

## Pre-auditoría y exportación (RF09, RF10)
```mermaid
flowchart TD
  A[GET /exports/tipo?periodo] --> B[Leer registros del periodo]
  B --> C[Validar con esquema Pydantic v1 y consistencia cruzada]
  C --> D{¿Errores?}
  D -- sí --> E[422 con informe: registro, campo y causa]
  D -- no --> F[Generar CSV UTF-8 o JSON versionado]
  F --> G[Registrar en bitácora]
  G --> H[Personal carga el archivo en el portal estatal]
```

## Verificación de ratios por franja (RF08)
```mermaid
flowchart LR
  A[Sala y fecha] --> B[Niños presentes por franja de 30 min]
  A --> C[Educadores en turno por franja]
  B --> D[Ratio de la banda de edad de la sala]
  C --> D
  D --> E{¿Educadores ≥ requeridos y grupo ≤ máximo?}
  E -- no --> F[Alerta con faltante]
  E -- sí --> G[Cumple]
```
