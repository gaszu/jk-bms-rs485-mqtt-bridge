# GASZU RS485 MQTT Bridge — firmware experiment 0.1.3

![GASZU Royal emblem](assets/branding/gaszu-logo.png)

**Complete public ESPHome configuration:** [gaszu-rs485-mqtt-bridge.yaml](gaszu-rs485-mqtt-bridge.yaml).
Download this single file into your ESPHome configuration directory; it retrieves
this project's own component from the fixed source commit. No separate component
copy or third-party external component is required. Add the following keys to your
local `secrets.yaml`, keeping its other entries unchanged (values below are placeholders):

```yaml
wifi_ssid: YOUR_WIFI_SSID
wifi_password: YOUR_WIFI_PASSWORD
mqtt_broker: YOUR_MQTT_BROKER
mqtt_port: 1883
mqtt_user: YOUR_MQTT_USER
mqtt_password: YOUR_MQTT_PASSWORD
ntp_server: YOUR_NTP_SERVER
```

Static addressing is optional and disabled in the example. No network identifiers,
credentials or device addresses from a real installation are included. Configuration
validation is not authorization to flash firmware or connect it to a live bus.

**Public test source 0.1.3, not a production release or installed replacement.** The Waveshare
ESP32-S3-RS485-CAN device receives the existing JK-BMS traffic, validates complete
transactions, decodes manufacturer register-page fields, and publishes native
MQTT Discovery. YamBMS remains the only master on RS485-2. No HA add-on decoder,
Node-RED or separate native configuration integration is needed in the proposed
architecture. The old working production add-on remains until verified migration.

```
YamBMS (master) <====== RS485-2 ======> JK-BMS addresses 1..15
                             |
                       isolated RX only
                             v
                   Waveshare ESP32-S3-RS485-CAN
                   UART -> validate -> decoder
                   -> MQTT publisher -> broker -> Home Assistant
```

## New in 0.1.3: English entities and exact cell voltage display
All Home Assistant labels are English. Matching parameters use the same suffix
as Syssi BLE (e.g. cell_voltage_1, state_of_charge, balancing); distinct quantities use independent English names. See [the full mapping](SYSSI-NAMING.md); internal MQTT unique IDs and state/config topics are
unchanged for compatibility. Cell voltage discovery explicitly suggests three
decimal places (millivolts), including minimum, maximum, average and delta.
The numeric payload, decoding, and read-only safety are unchanged.
Existing HA entity IDs require the reviewed rename procedure; user precision
overrides can take precedence over discovery suggestions.

## 0.1.2 baseline: short HA entity ID suggestions

All 808 default entity ID suggestions follow `jkbms_bms_<address>_<field>`,
for example `binary_sensor.jkbms_bms_1_balancing`. The configurable
`entity_id_prefix` defaults to `jkbms`; choose distinct prefixes for multiple
buses. MQTT unique IDs, device identifiers, state and discovery topics retain
the technical bridge ID. Existing HA registry entries **will not rename
automatically** from a new discovery suggestion. See the [safe migration plan](MIGRATION.md),
offline planner and guarded registry rename utility. The tool defaults to
read-only and requires a separately reviewed manifest plus explicit apply and
backup/Recorder acknowledgement. No deletion, recreation or registry action
has been performed.

## 0.1.1 baseline: device display name

MQTT device names are now exactly **JK-BMS 1**, **JK-BMS 2**, etc., with no
bridge namespace in the visible name. All 808 discovery definitions,
unique IDs, topic mapping, telemetry and guard behavior remain unchanged
for the same bridge ID. Existing manually renamed devices may retain their
user name in Home Assistant. See the [migration plan](MIGRATION.md); display
names alone do not authorize a namespace migration or deletion.

## New in 0.1.0: passive settings and additional DATA

The existing 66 per-BMS MQTT definitions remain unchanged in identity and
semantics. New **63 read-only SETUP settings, 70 additional DATA diagnostics,
3 separate SETUP age/status diagnostics**: 202 definitions per addressed BMS,
808 for four. The 63 settings are read-only (252 for four modules). All additions are
diagnostics, no command entities. Public regression fixtures are synthetic. Default mode
800 meaningful synthetic state topics, candidate bench 808; 8 prior phase
definitions remain unavailable by default, full live validation outstanding.
Detailed field list, exclusions, primary provenance and independent SETUP
freshness are in [SETTINGS.md](SETTINGS.md). The full V1.0/V1.1 factual source
catalog is separate in [docs/register-catalog](docs/register-catalog/README.md).
Independent project source: https://github.com/gaszu/jk-bms-rs485-mqtt-bridge .

## Existing 0.0.2 baseline (preserved)

- **66 compatible MQTT Discovery identities per observed BMS: 61 sensors and
  five binary sensors.** Four addresses produce 264 definitions. The current
  implementation supports 64 meaningful states (61 telemetry plus three
  diagnostics) per address, subject to valid data, configuration and clock.
  Two fields (`charge_status`, `charge_status_time`) lack a manufacturer
  definition for this proprietary DATA profile. The default profile leaves
  them explicitly unavailable; separate **experimental opt-in**
  `jk02_32s_candidate` publishes the independently corroborated candidate
  bytes. Four simulated modules emit 264 actual topics in candidate mode;
  FW15 changes to stages 1/2 are not verified. Never claim 264 fully verified values. Previous experiment
  provided only 22 fields.
- Isolated bench namespace (`gaszu-esp32-bench`), existing scalar topic and ID
  contract, per-address discovery/freshness, non-retained measurements, retained
  availability, native LWT. Bounded queue of one latest observation per address;
  round-robin publication, no unbounded retry queue. Setup validity separate from
  DATA freshness. Timestamp only from synchronized UTC clock; age monotonic.
- Independent protocol research supports structural alignment of the DATA and
  SETUP payload profiles with manufacturer register pages 0x1200 and 0x1000.
  This mapping does not prove firmware-wide compatibility. Only synthetic tests
  are distributed, not private observations or captures.
- **Read-only**: no TX, command topics, write registers, active polling, reset or
  control. See [future optional control and full settings discovery](CONTROL-FUTURE.md).

Full tested contract and limitations: [TELEMETRY.md](TELEMETRY.md).

## Hardware and setup

Use the standalone YAML above. For development from a local checkout, alternatively
use `examples/waveshare-native.yaml` with local `components/`. The
ESPHome receiver GPIO18 RX, GPIO21 forced LOW by boot 700, 115200 baud 8N1 with
4096-byte RX buffer. No TX or automatic direction control. Supply and termination
must follow manufacturer documentation. Bench-verify reset/boot/OTA direction
before connecting; software cannot guarantee transceiver state through reset.
Node `gaszu-rs485-mqtt-bridge`, friendly name **GASZU RS485 MQTT Bridge**. Original
working sniffer remains rollback, renaming can change mDNS/native API pairing.
Do not run two devices with same IP or MQTT publisher identity. The sample is
for a trusted isolated network; configure own broker credentials and NTP server
via ESPHome `secrets.yaml` (never commit it). Configure TLS appropriately where
required. Do not copy the bench ID to an existing production publisher.

## Migration (not performed)

1. Verify complete field semantics—including status/time and physical probe
   numbering—with synchronized primary documentation/independent observations.
   No raw captures in Git. Preserve the old working firmware and configuration.
2. Validate target config, compile, bench-test power/reset and runtime load,
   check MQTT and availability; verify YamBMS is undisturbed. First trial in a
   **separate namespace**, do not publish fake or stale values. No OTA until approved.
3. Only after acceptance, agree the precise existing identity/history transition.
   Same scalar keys and unique IDs can assist migration, but no guarantee for
   every dashboard/Recorder history; no global MQTT or Recorder purge. Verify
   references and stop the former publisher before reusing its identity.
4. Retire the existing add-on/native configuration companion only after the new
   complete architecture is proven. Preserve the historical repository, tag and
   licensing; later mark maintenance/end with pointer. No EOL yet.

## Offline validation

```sh
g++ -std=c++17 -Wall -Wextra -Werror -I components/gaszu_rs485_reader tests/wire.cpp -o /tmp/gaszu-wire-test
/tmp/gaszu-wire-test
g++ -std=c++17 -Wall -Wextra -Werror -I components/gaszu_rs485_reader tests/freshness.cpp -o /tmp/gaszu-freshness-test
/tmp/gaszu-freshness-test
g++ -std=c++17 -Wall -Wextra -Werror -I tests/mock -I components/gaszu_rs485_reader tests/reader.cpp -o /tmp/gaszu-reader-test
/tmp/gaszu-reader-test
/tmp/gaszu-reader-test candidate
python3 -B tests/test_passive_scope.py
```

Private capture replay is supported as a local argument to `gaszu-wire-test`;
add `candidate` as second argument to explicitly test that experimental profile.
No capture, actual measurements, credentials, or firmware images are distributed.
The host synthetic MQTT/UART/RTC test verifies all 808 definitions; 800
meaningful scalar topics in default mode (8 explicitly unavailable), and 808
in candidate opt-in mode when valid SETUP and UTC are available. Tests cover
reconnect/independent expiry/clock failure,
field validity and no control. Static tests ensure future control comments stay
inert. Actual ESPHome 2026.12.2 config validation passed, plus negative TX guard;
actual target compilation was performed locally with placeholder secrets. Bench
execution, network interoperability, full live acceptance and missing field proof
remain required. No installation or release performed.

## Provenance

Manufacturer primary sources are listed in [TELEMETRY.md](TELEMETRY.md).
The receiver/adapter were written independently using independent protocol observations,
manufacturer register facts and existing MQTT *interface contract*. The author
has previously seen earlier reference work, so no clean-room claim. MIT-marked
original adapter files use `LICENSE-MIT.txt`; wire/profile evidence is pending
licensing review. No blanket MIT grant over inherited code, no code copied or
translated from the old parser. Actual primary docs and private captures are not
redistributed. Prior PolyForm runtime/source/license/history remain unchanged.

ESPHome 2026.12.2 / ESP-IDF 6.1.1 target compilation passed locally with
placeholder credentials. Actual runtime heap/load and physical RS485 behavior
remain untested. No OTA, firmware image or production release.
