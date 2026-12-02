# Matriz requisitos ↔ pruebas ↔ resultados

Generada con `scripts/build_matrix.py` a partir de las marcas `@pytest.mark.req` y `docs/evidencia/junit.xml`.

| ID | Requerimiento | Prior. | Estado | Pruebas | Resultado |
|---|---|---|---|---|---|
| RF01 | Gestión de fichas e inscripciones | Must | Implementado | test_functional::test_rf01_create_edit_and_deactivate_child<br>test_functional::test_rf01_required_fields_and_referential_integrity | **PASA** |
| RF02 | Registro de asistencia diaria | Must | Implementado | test_functional::test_rf02_invalid_and_duplicate_attendance_rejected_atomically<br>test_functional::test_rf02_whole_group_in_one_request_and_hours<br>test_synthetic::test_generator | **PASA** |
| RF03 | Elegibilidad de subsidio (tarifa plana por horas) | Must | Implementado | test_functional::test_rf03_eligibility_matches_rule_matrix<br>test_subsidy::test_below_threshold_has_no_flat_fee<br>test_subsidy::test_negative_hours<br>test_subsidy::test_tiers | **PASA** |
| RF04 | Parametrización normativa con vigencia | Must | Implementado | test_functional::test_rf04_changing_a_parameter_changes_results_without_code<br>test_functional::test_rf04_validity_history_is_kept | **PASA** |
| RF05 | Cálculo de split billing | Must | Implementado (supuesto: aporte = tarifa centro − tarifa plana) | test_functional::test_rf05_billing_run_and_no_double_billing<br>test_functional::test_rf05_parent_plus_state_equals_total<br>test_functional::test_rf05_rounding_rule_half_up<br>test_functional::test_rnf02_simulated_failure_rolls_back_everything | **PASA** |
| RF06 | Facturación y pagos | Should | Implementado (estado de cuenta por API) | test_functional::test_rf06_balance_is_billed_minus_paid | **PASA** |
| RF07 | Personal y turnos | Should | Implementado | test_functional::test_rf07_staff_hours_per_room | **PASA** |
| RF08 | Verificación de ratios educador/niño | Must | Implementado | test_functional::test_rf08_ratio_alerts_by_room_and_slot<br>test_ratios::test_band_boundaries<br>test_ratios::test_empty_group_and_negative_age<br>test_ratios::test_group_size_limit<br>test_ratios::test_infant_ratio_ok_and_violation<br>test_ratios::test_mixed_age_majority_rule<br>test_ratios::test_mixed_age_not_allowed_under_19_months<br>test_ratios::test_rest_period_relaxes_ratio | **PASA** |
| RF09 | Exportación CSV/JSON | Must | Implementado (asistencia y facturación) | test_functional::test_rf09_billing_export<br>test_functional::test_rf09_exports_validate_against_schema_utf8 | **PASA** |
| RF10 | Pre-auditoría y validación | Must | Implementado | test_functional::test_rf10_detects_attendance_without_enrollment<br>test_functional::test_rf10_preaudit_detects_all_seeded_errors | **PASA** |
| RF11 | Tableros de resumen | Could | Implementado (tablero web y endpoint /dashboard) | test_functional::test_presentation_layer_is_served<br>test_functional::test_rf11_dashboard_matches_control_queries | **PASA** |
| RF12 | Roles y bitácora de auditoría | Must | Implementado (roles por cabecera; sin tokens) | test_functional::test_rf12_roles_and_audit_log | **PASA** |
| RNF01 | Desempeño: p95 < 200 ms; cierre ≤ 30 s | Must | Medido en local con PostgreSQL | test_performance::test_oe3_attendance_export_of_synthetic_month_validates_100_percent<br>test_performance::test_rnf01_monthly_close_under_30s_and_audit_ok<br>test_performance::test_rnf01_p95_under_200ms_for_rule_endpoints | **PASA** |
| RNF02 | Atomicidad ACID de operaciones críticas | Must | Implementado | test_functional::test_d1_engine_is_postgresql<br>test_functional::test_rnf02_simulated_failure_rolls_back_everything | **PASA** |
| RNF03 | Modelo en 3FN con integridad referencial | Must | Implementado (ver docs/verificacion_3fn.md) | test_functional::test_d1_engine_is_postgresql<br>test_functional::test_rnf03_every_reference_column_has_foreign_key_and_dictionary_is_complete | **PASA** |
| RNF04 | Capas desacopladas; cobertura ≥ 80 % del dominio | Must | Implementado | test_architecture::test_application_has_no_sql_and_api_has_no_data_access<br>test_architecture::test_domain_is_independent | **PASA** |
| RNF05 | Seguridad y privacidad (TLS, cifrado en reposo) | Must | Parcial: solo datos sintéticos y roles; TLS/cifrado pendientes | — | **SIN PRUEBA AUTOMÁTICA** |
| RNF06 | Esquemas de exportación versionados | Must | Implementado | test_functional::test_rf09_exports_validate_against_schema_utf8<br>test_functional::test_rnf06_schema_is_versioned | **PASA** |
| RNF07 | Cambios normativos por configuración | Should | Implementado | test_functional::test_rf04_changing_a_parameter_changes_results_without_code | **PASA** |
| RNF08 | Usabilidad: asistencia en ≤ 3 pasos | Should | Parcial: formulario web de asistencia de grupo en 1 paso; falta recorrido cognitivo con usuarios | test_functional::test_presentation_layer_is_served<br>test_functional::test_rf02_whole_group_in_one_request_and_hours | **PASA** |

**Resumen**: 19/20 requerimientos con pruebas automáticas aprobadas; 1 sin prueba automática.