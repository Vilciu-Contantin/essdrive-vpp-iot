# MQTT Contract

## Topic layout
`essdrive/v1/{tenant_id}/{plant_id}/{device_id}/{message_type}`

Message types: `telemetry`, `status`, `commands`, `command-result`.

## Operational states
- ONLINE: heartbeat/telemetry received within the configured timeout.
- OFFLINE: administratively stopped or clean disconnect.
- COMMUNICATION_LOST: MQTT heartbeat or Last Will indicates connection loss.
- GRID_LOST: only an electrical measurement/protection signal or trusted device event confirms loss of grid. Never infer it from network connectivity.

## Command lifecycle
`PENDING -> SENT -> ACKNOWLEDGED | FAILED | EXPIRED`

Starter allows only `PING` and `REQUEST_STATUS`. Actuating commands require device-specific safety design, role authorization, validation, audit logging, idempotency, expiry and confirmation.
