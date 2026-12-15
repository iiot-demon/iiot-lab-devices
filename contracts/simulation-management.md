# Research-only management API

Each device listens on port 8000 (SIM_HTTP_BIND or --http-port).
Configure SIM_TOKEN consistently on management, devices and plant.
Authorization: Bearer <token>. /fault and /truth are disabled if no token
is configured. New IoT physical endpoints require a token. Legacy production
/value and /physical accept internal requests without a token only for compatibility
with the existing lab deployment. Do not expose port 8000 on production networks.

GET /health: process liveness, not sensor freshness.
GET /truth: researcher-only state.
POST /fault: configure a simulated fault (JSON).
GET /physical: actual actuator/occupancy/ventilation state used by physics.
POST /value: plant updates a production sensor, preserving its fault behavior.
GET /state: legacy production device observation (not ground truth).

| Device | JSON fault examples |
|---|---|
| temperature, level | {"mode":"bias","bias":10}, {"mode":"frozen"} |
| valve, heater | {"mode":"stuck_off"}, {"mode":"stuck_on"}, {"mode":"false_report_off"}, {"mode":"false_report_on"}, {"mode":"concealed_stuck_off"}, {"mode":"concealed_stuck_on"} |
| camera | {"mode":"normal","people":7,"motion":0.9}, {"mode":"obstructed"}, {"mode":"displaced"}, {"mode":"offline"}, {"mode":"frozen"} |
| environment | {"ventilation_mode":"stuck_off"}, {"smoke":true}, {"mode":"co2_bias"}, {"mode":"offline"}, {"mode":"frozen"} |
| energy | {"mode":"overload"}, {"mode":"power_bias"}, {"mode":"offline"}, {"mode":"frozen"} |

All support {"mode":"normal"}. Camera occupancy and environment smoke/fan
are independent settings; restore those explicitly as needed. Restoring a mode
does not reset physical state or energy accumulation. Restart for initial state.
Fault state is in-memory and resets on process restart.

Management console: GET /, GET /api/<device>/truth, POST /api/<device>/fault.
It proxies only a fixed device allowlist, logs successful changes with timestamps
from the container logging driver, and never forwards fault labels to MQTT.
SIM_HOST_SUFFIX supports a dedicated management-network DNS alias (e.g. -mgmt).
Use a separate network and bind SIM_HTTP_BIND to its specific interface address.
Management HTTP is plaintext: use a local isolated network or SSH tunnel, not
an exposed web service. Token is entered in the browser, not baked into HTML.
