# Verificación de 3FN por dependencias funcionales

Criterio: cada atributo no clave depende de la clave completa y solo de ella (sin dependencias parciales ni transitivas).

| Tabla | Clave | Dependencias funcionales | Resultado |
|---|---|---|---|
| guardian | id | id → name, email | 3FN |
| room | id (code UQ) | id → code, band_code; code → band_code | 3FN (code es clave candidata) |
| child | id (code UQ) | id → code, first_name, last_name, birth_date, guardian_id | 3FN |
| enrollment | id | id → child_id, room_id, monthly_center_fee, start_date, end_date | 3FN |
| attendance | id (child_id, day UQ) | id → child_id, room_id, day, check_in, check_out | 3FN (las horas de permanencia se derivan, no se almacenan) |
| educator | id (code UQ) | id → code, name, certification | 3FN |
| shift | id | id → educator_id, room_id, day, start_time, end_time | 3FN |
| ratio_rule | id | id → band_code, min/max_months, ratio, max_group, rest_ratio, vigencia | 3FN |
| fee_tier | id | id → code, min/max_hours, monthly_fee, vigencia | 3FN |
| invoice | id (child_id, period UQ) | id → hours, tier, center_fee, parent_fee, state_contribution | 3FN con **desnormalización intencional** (ver abajo) |
| payment | id | id → invoice_id, amount, paid_on | 3FN |
| audit_log | id | id → at, username, role, action, entity, entity_id, detail | 3FN |

**Desnormalización declarada**: `invoice` guarda horas, tramo y montos calculados. Son una *instantánea histórica* del cierre mensual: si cambian las tarifas o la asistencia después, la factura emitida no debe mutar. Se justifica por requisito de auditoría (RF12), no por conveniencia de consulta.

**Referencias lógicas sin FK** (declaradas): `room.band_code` → `ratio_rule.band_code` (la regla tiene varias filas por vigencia, por lo que no es clave única) y `audit_log.entity_id` (referencia polimórfica).
