# Passively observed settings and diagnostics — 0.1.3

0.1.3 provides English labels and explicit numeric precision; 0.1.2 shortens default entity suggestions; unique IDs and topics stay unchanged. 0.1.1 changes display names only; 0.1.0 settings and DATA semantics remain unchanged.

The new extension preserves all existing 66 per-BMS MQTT identities. It adds
**63 read-only SETUP fields, 70 additional DATA diagnostics and three SETUP
freshness diagnostics** per discovered BMS, for 202 definitions/device and 808
for four. In default charge-stage mode, eight of those definitions remain
unsupported; with the separately approved isolated candidate mode all 808
synthetic state topics are published when valid data/SETUP/time exist. This is
not a claim of 808 independently calibrated live values. Unknown settings or inactive alarms are never replaced with synthetic zero.

## Evidence and bounds

Primary manufacturer generic [Modbus RS485 V1.1](https://www.jkbms.net/downloads/files/manuals-2026.07/JKBMS-RS485-Modbus-Protocol-V1.1.pdf)
settings 0x1000 pages 6–8, DATA 0x1200 pages 8–12. Independent factual catalog
in [docs/register-catalog](docs/register-catalog/README.md) retains V1.0 and V1.1
separately, 618 fields, source addresses/hashes/unit/range/firmware status. It
is not a transport or permission to write. No firmware-version assumption from
protocol-version names. Only V1.1 aligned manufacturer facts in the observed
proprietary **11 + 300 + 8** profile are used. The recorded request and ACK CRCs,
record SUM8, echo and record type all must match. SETUP also requires its
embedded address at @270 equal the request/ACK identity and 16-cell count at
@114. The selected 63 settings and 70 DATA fields are validated against the
independent catalog and synthetic records. No record bytes, actual private
measurements or identifiers are published. This is a structural profile,
not hardware calibration or compatibility with all model/FW variants.
Supported physical address range 1–15.

`@` means byte offset from start of the 300-byte record; public register-page
index + observed 6-byte prefix (little-endian). `extra_fields.h` is a static
allowlist with compile-time bounds (`offset >= 6`, `offset+width <= 299` so
never overlaps header/checksum); tests compare exact SETUP keys, units, widths,
scales, bit indexes and offsets to the independent V1.1 catalog. Every entry
uses a known scalar type/bitmask/bool. Documented ranges are explicitly unknown
where the generic manufacturer map does not provide them. We do **not** infer
safe setting ranges from integer type, a sample, model specs or factory defaults.

## SETUP fields (63)

| Group | Documented record positions | Meaning/units |
|---|---|---|
| Voltage settings | @6–46 in 4-byte steps | 11 × u32 mV → V (sleep, UV/UV recovery, OV/OV recovery, balance delta, SOC100, SOC0, RCV, RFV, poweroff) |
| Current and delays | @50–78 in 4-byte steps | 8 × u32 mA → A or seconds (charge/discharge overcurrent and time/recovery, short-circuit recovery, max balance current) |
| Temperature protections | @82–110 in 4-byte steps | 8 × i32 deci-°C → °C (charge/discharge overtemp/recovery, charge undertemp/recovery, MOS protection/recovery) |
| Cell count and enables | @114,118,122,126 | 4 × u32, 16 cells for this profile; charge/discharge/balance-enable 0/1 only |
| Capacity and timing | @130,134,138 | 3 × u32, design capacity mAh → Ah, short-circuit delay µs, balance-start voltage mV → V |
| Configured wire compensation | @142+4·(i−1) for cells 1–16 | 16 × u32 µΩ → mΩ, separate from measured DATA wire resistance; zero can be real configured value |
| Embedded address, pre-discharge time | @270,274 | 2 × u32, address identity check and seconds |
| Feature flags | @282 u16 bits 0–9 | 10 read-only flags (heat, sensor bypass, GPS heartbeat, port selector 0 CAN/1 RS485, LCD always on, special charger, smart sleep, parallel module disable, timed storage, float mode); no controls |
| Smart sleep time | @286 u8 | hours |

Not exposed: configured compensation for cells 17–32 (not physical on this
16S profile), unlabelled data-enable byte @287, undocumented gaps/extension
bytes, reset/emergency triggers or any W-only actions. The full catalog contains
rows for reference only. `DevAddr` unit printed ambiguously; only the raw
integer that matches the request/ACK address is published. Type-03/INFO
model/HW/FW records are not decoded by this profile. No fake strings or
forced query. Readable configuration fields with no documented range remain
raw read-only values only; no editable HA controls.

## Additional DATA diagnostics (70)

- Three manufacturer register readings: higher-resolution pack voltage @150,
  reported cell average @74 and delta @76, independent of existing computed
  summary. Raw cell existence mask @70 and wire-alarm mask @146; sixteen
  physical wire alarm flags (bits 0–15). Units as manufacturer map.
- Raw alarm word @166 and 22 named documented bits 0–21. Unknown alarm bits and
  two manufacturer labels without explicit bit indexes are not interpreted.
  Raw UserAlarm @192 and UserAlarm2 @200 (no guessed subfields). Active alarm behavior needs natural independent observation.
- Balancing direction code @172 (0/1/2), precharge @191 (strict 0/1), six
  protection recovery timer registers @202–212 (seconds), raw temperature
  presence mask @214 and six documented lower bits (manufacturer channels,
  not assumed physical BLE ordering). MOS channel polarity follows documented
  group, physical channel presence/absence not hardware qualified.
- Read-only emergency timer @218 (seconds), current sensor voltages @222/224
  (mV→V), charger detection @245 (0/1), system run ticks @246 (0.1s→s),
  manufacturer TempBat3 @254 (bit3 presence, °C; not the historical BLE probe3
  entity, which remains @258), RTC counter @262 **raw** (tick unit unspecified,
  not converted to timestamp), sleep entry counter @270 (seconds), parallel
  module status @274 (0/1). No charge/calibration/emergency commands.

Not exposed: raw max/min cell index with unspecified base (existing computed
1-based indexes are preserved), undocumented higher bitmaps/labels, calibration
factor with unknown scale @220, FLOAT correction @226 with unknown byte/word
order, reserved bytes. Stage/time behavior remains the 0.0.2 explicit bench-only
candidate, default disabled. No hardware status inferred from unknown extension.

## MQTT and freshness

Original 66 topics/unique IDs, discovery domains, units and optional charge-stage
behavior preserved. New read-only diagnostic IDs `jkbms_{bridge_id}_bms_{n}_setting_{key}`
and `..._data_{key}` attach to the same BMS device; state topic
`jkbms_bridge/{bridge_id}/BMS_{n}/settings/{key}` or `/data/{key}`. Each new field
has separate retained `/availability` topic; invalid sentinel/enum/absent
sensor stays unavailable. Scalar states are not retained, no `command_topic`,
no write subscription. SETUP snapshots are per-address and valid independently
of DATA; `setup_freshness_ms` defaults 60000 (DATA 30000); neither one refreshes
the other. Invalid embedded address invalidates settings without fabricating
new time/value. SETUP alone does not create a new pack; discovery requires
valid addressed DATA. Once discovered, settings can update while DATA stale;
SETUP stale only disables settings, and existing `Switch_Balance` only receives
fresh settings. Per-field TTL/availability, no stale cached setup beyond the
limit even during a queued publish. Bridge MQTT loss invalidates both domains
and native LWT. Three new SETUP diagnostics: reason, last valid SETUP UTC (only
when clock valid), monotonic age; last valid age/timestamp remain diagnostic
when stale. Clock invalid is explicitly unavailable, not a fake date.

The publisher processes at most four pack service steps per loop in round-robin,
with one latest DATA and one latest SETUP snapshot per address, no unbounded
message queue or data log. Test configuration largest discovery topic+payload
998 bytes in 0.1.3, 961 in 0.1.2 (997 in 0.1.1, 1015 in 0.1.0); native ESPHome 2026.12.2 ESP32 MQTT backend uses [4096-byte buffer](https://github.com/esphome/esphome/blob/2026.12.2/esphome/components/mqtt/mqtt_backend_esp32.h).
Actual broker throughput and runtime heap on device must still be measured.
No physical installation, active query, actual broker validation or OTA yet.
