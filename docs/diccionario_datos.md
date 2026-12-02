# Diccionario de datos

Generado automáticamente desde `app/infrastructure/models.py` (12 tablas).

## audit_log

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| at | DATETIME | no |  | Momento del evento |
| username | VARCHAR(60) | no |  | Usuario que actuó |
| role | VARCHAR(20) | no |  | Rol con el que actuó |
| action | VARCHAR(40) | no |  | Acción (create, update, delete, billing_run...) |
| entity | VARCHAR(40) | no |  | Entidad afectada |
| entity_id | VARCHAR(40) | sí |  | Identificador de la entidad |
| detail | VARCHAR(300) | sí |  | Detalle legible del cambio |

## educator

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| code | VARCHAR(20) | no | UQ | Código único del educador |
| name | VARCHAR(120) | no |  | Nombre completo |
| certification | VARCHAR(20) | no |  | Nivel de certificación (Level 1-3) |

## fee_tier

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| code | VARCHAR(20) | no |  | Código del tramo (FULL_TIME, PART_TIME) |
| min_hours | NUMERIC(8, 2) | no |  | Horas mensuales mínimas (incluidas) |
| max_hours | NUMERIC(8, 2) | sí |  | Horas mensuales máximas (excluidas) |
| monthly_fee | NUMERIC(10, 2) | no |  | Tarifa mensual plana para la familia (CAD) |
| valid_from | DATE | no |  | Inicio de vigencia |
| valid_to | DATE | sí |  | Fin de vigencia; nulo = vigente |

## guardian

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| name | VARCHAR(120) | no |  | Nombre completo del tutor |
| email | VARCHAR(120) | sí |  | Correo de contacto |

## ratio_rule

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| band_code | VARCHAR(20) | no |  | Código de la banda de edad |
| min_months | INTEGER | no |  | Edad mínima en meses (incluida) |
| max_months | INTEGER | sí |  | Edad máxima en meses (excluida); nulo = sin tope |
| ratio | INTEGER | no |  | Niños por educador |
| max_group | INTEGER | no |  | Máximo de niños por grupo |
| rest_ratio | INTEGER | sí |  | Niños por educador en descanso |
| valid_from | DATE | no |  | Inicio de vigencia |
| valid_to | DATE | sí |  | Fin de vigencia; nulo = vigente |

## room

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| code | VARCHAR(40) | no | UQ | Código único de la sala |
| band_code | VARCHAR(20) | no |  | Banda de edad que atiende la sala (ver ratio_rule.band_code) |

## child

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| code | VARCHAR(20) | no | UQ | Código único del niño (seudónimo) |
| first_name | VARCHAR(60) | no |  | Nombre |
| last_name | VARCHAR(60) | no |  | Apellido |
| birth_date | DATE | no |  | Fecha de nacimiento |
| guardian_id | INTEGER | no | FK → guardian.id | Tutor responsable |

## shift

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| educator_id | INTEGER | no | FK → educator.id | Educador del turno |
| room_id | INTEGER | no | FK → room.id | Sala cubierta |
| day | DATE | no |  | Fecha del turno |
| start_time | TIME | no |  | Inicio del turno |
| end_time | TIME | no |  | Fin del turno |

## attendance

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| child_id | INTEGER | no | FK → child.id | Niño que asistió |
| room_id | INTEGER | no | FK → room.id | Sala donde estuvo |
| day | DATE | no |  | Fecha de asistencia |
| check_in | TIME | no |  | Hora de entrada |
| check_out | TIME | no |  | Hora de salida |

Restricción única: (child_id, day)

## enrollment

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| child_id | INTEGER | no | FK → child.id | Niño inscrito |
| room_id | INTEGER | no | FK → room.id | Sala asignada |
| monthly_center_fee | NUMERIC(10, 2) | no |  | Tarifa mensual completa del centro (CAD) |
| start_date | DATE | no |  | Inicio de la inscripción |
| end_date | DATE | sí |  | Fin (baja lógica); nulo si está vigente |

## invoice

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| child_id | INTEGER | no | FK → child.id | Niño facturado |
| period | VARCHAR(7) | no |  | Mes facturado (AAAA-MM) |
| hours | NUMERIC(8, 2) | no |  | Horas del mes (instantánea al cerrar) |
| tier | VARCHAR(20) | sí |  | Tramo aplicado; nulo si no aplica tarifa plana |
| center_fee | NUMERIC(10, 2) | no |  | Tarifa completa del centro |
| parent_fee | NUMERIC(10, 2) | no |  | Copago de la familia |
| state_contribution | NUMERIC(10, 2) | no |  | Aporte estatal |

Restricción única: (child_id, period)

## payment

| Atributo | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| id | INTEGER | no | PK | Identificador interno |
| invoice_id | INTEGER | no | FK → invoice.id | Factura abonada |
| amount | NUMERIC(10, 2) | no |  | Monto pagado (CAD) |
| paid_on | DATE | no |  | Fecha de pago |

**Cobertura**: 70/70 atributos con descripción.