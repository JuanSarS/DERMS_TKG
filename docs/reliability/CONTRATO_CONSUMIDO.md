# Contrato consumido

Consultar `DT_OpenDSS_cloud/docs/reliability/ENGINE_CONTRACT.md`. Se usan `/simulations/{id}/qsts/interactive/{start,step,restart}`, `/thermal-history`, `/reliability/evaluate` y `/controls/storage/{element}`. El cliente rechaza un host distinto de localhost, 127.0.0.1 o ::1. La autenticación permanece en backend y usa el cliente existente.

DERMS usa potencia de batería positiva para cargar; el motor usa positiva para descargar: `motor_kw = -battery_kw`. Se comprueba estado APPLIED, convergencia y potencia observada con tolerancia explícita. Un Storage ausente detiene la fase con PARTIAL. Los resultados anuales de SAIDI/SAIFI no son índices instantáneos de cada paso.

`POST /api/reliability-runs` acepta `session_id`, `profile`, `scenario`, `objective`, `engine_load_multipliers`, `reliability_inputs`, `stress_asset`, `lambda_unit`, `increment_per_overload_hour`, `calibration_source`, `storage_element`, `storage_bus`, `readback_tolerance_kw` y `operational_events`; OpenAPI describe el esquema. Hasta 48 pasos. La sesión debe existir en el motor local y contener el circuito y Storage deseados.
