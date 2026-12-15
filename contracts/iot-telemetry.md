# Simulated IoT telemetry v1

The device publishes JSON every two seconds (configurable), MQTT QoS 0, not retained.
Topics: factory/ot/camera/camera-01, factory/ot/environment/environment-01,
factory/ot/energy/energy-01. The existing gateway forwarder subscribes to factory/ot/#.
New devices need a reachable broker; this repository does not configure gateway routing.

Every payload contains schema_version=1, device_id, category, boot_id (UUID),
sequence (positive integer increasing per boot), timestamp (UTC ISO 8601).
Offline mode stops publications; frozen mode replays the last payload verbatim.
Consumers should detect stale receipt time, repeated sequence and changed boot ID.
No ground-truth fault labels appear in telemetry.

| Category | Fields |
|---|---|
| camera | zone, person_count (0–10 or null when obscured), motion_score (0–1 or null), visibility (0–1), scene_change (0–1) |
| environment | zone, ambient_temperature_c, humidity_pct, co2_ppm, pm25_ug_m3, smoke_detected, ventilation_command_pct, ventilation_speed_pct |
| energy | power_kw, energy_kwh (cumulative since process start), voltage_v, current_a, inputs_valid (false if dependent physical states unavailable) |

Camera values are synthetic metadata, not actual RTSP or computer vision.
A low visibility reading suggests obstruction, not proof of malicious intent.
Occupancy above two is an illustrative restricted-area policy.
CO2 > 1500 ppm, or ventilation demand with zero measured speed, are
illustrative experiment thresholds, not occupational safety limits.
Energy current is a simplified single-phase unity-power-factor calculation.

MQTT_HOST, MQTT_PORT, MQTT_USERNAME, MQTT_PASSWORD, MQTT_TLS (0/1),
MQTT_CA_FILE, MQTT_CERT_FILE, MQTT_KEY_FILE are environment settings.
TLS verifies broker hostname and certificates. No TLS bypass is provided.
