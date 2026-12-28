# Changelog

## 0.1.3 — English presentation and display precision
- Syssi-compatible English HA labels/IDs replace French names; explicitly distinct names for different quantities; MQTT identities/topics unchanged.
- Publish suggested display precision from existing numeric metadata (cell voltage: 3).
- Update reviewed migration tools/tests for exact English IDs, including 0.1.2 short names.


## 0.1.2 — public test source (offline development)

- Short HA default entity ID suggestions `jkbms_bms_<address>_<field>` for 808 definitions; optional multi-bus prefix.
- All MQTT unique IDs, device identifiers, topics and decoding/guard behavior preserved.
- Offline migration planner plus guarded explicit-apply, readback-verified HA registry rename; no deployment.

## 0.1.1 — public test source (offline development)

- Device display names: `JK-BMS <address>`, without a namespace suffix.
- All 808 definitions and their existing identifiers/topics remain stable for the same bridge ID.
- Cross-bridge identity checks, migration plan and read-only timestamp diagnosis. No deployment.

## 0.1.0 — public test source (offline development)

- 63 passive read-only SETUP settings, 70 DATA diagnostics, three SETUP freshness diagnostics.
- Preserves 66 previous MQTT definitions, 202/device, 808 for four; separate SETUP validity, embedded address check, per-field availability.
- Manufacturer factual V1.0/V1.1 catalog and explicit exclusions; model/HW/FW absent, no fabricated data.
- Actual ESP32-S3 compile passed; no OTA, release or HA changes.
- Complete standalone public YAML with pinned own Git source; local secrets only.

## 0.0.2 — public test source (offline development)

- Exact 66-entity scalar MQTT interface; four-pack synthetic regression verifies
  264 discovery definitions. Default 256 meaningful states, candidate stage mode
  264 meaningful synthetic topics; actual FW15 phase changes not yet confirmed.
- Independently mapped V1.1 telemetry, per-address fresh SETUP balance-enable,
  preserved physical BLE probe identity, per-field invalidity and diagnostic UTC/age.
- Explicit opt-in stage candidate, default disabled. No TX, no commands, no OTA.
- Target ESPHome pinned, original approved branding and source manifest.

## 0.0.1 — initial offline experiment

- RX-only Waveshare reader;
  22 telemetry entities per pack, native MQTT discovery, LWT and stale handling.
- Initial full ESP32-S3 compilation passed. No released or installed firmware.
