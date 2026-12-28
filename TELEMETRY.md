# Exact historical 66-entity contract and independent evidence

Since 0.1.2 HA default entity suggestions are `jkbms_bms_<address>_<field>`; device/unique IDs and MQTT topics retain the original bridge namespace. For 0.1.0 additional fields see [SETTINGS.md](SETTINGS.md). The original 66 identities remain unchanged.

In 0.1.3 visible labels are English and fractional numeric fields carry their existing precision in MQTT Discovery; the 64 cell voltages explicitly use three decimals. The legacy keys below are transport keys only. See [Syssi-compatible naming](SYSSI-NAMING.md) for all user-facing suffixes.

## Supported profile and limits

Manufacturer [JK RS485 Modbus V1.1 (2024.02), pp. 6, 9–12](https://www.jkbms.net/downloads/files/manuals-2026.07/JKBMS-RS485-Modbus-Protocol-V1.1.pdf)
provides register layout/types/units. It does not specify the proprietary
broadcast envelope. Independent protocol research supports an 11-byte request,
300-byte record and eight-byte acknowledgement profile, with checksums and
address matching. Other variants and address 0 are rejected; only the 16-cell
mask is supported. The DATA and SETUP payload mapping uses little endian and
record offset equal to manufacturer byte offset + 6. This is not a universal
manufacturer claim. No real capture or installation-specific evidence is
included here; synthetic tests exercise supported behavior.

## Contract keys (63 telemetry + 3 diagnostics)

In the isolated namespace, scalar state topic is `jkbms_bridge/{bridge_id}/BMS_{n}/{key}`;
unique/device/entity IDs preserve the established pattern `jkbms_{bridge_id}_bms_{n}_{lowercase_key}`
and `jkbms_{bridge_id}_bms_{n}`. Diagnostics state topic uses `/diagnostics/{key}`
and `_diag_{key}` in IDs. All fields are sensors except five explicitly binary
read-only states. No control entities. MQTT Discovery uses the `sensor` or
`binary_sensor` domain and stable `default_entity_id`/`object_id`. Dual global
and per-address availability; diagnostics also separate address-seen and UTC
availability. Non-retained scalar states, retained config/availability. Existing
`legacy_ids: true` identity migration is not implemented by this experiment.

| Existing key | Domain / units | Delivered semantics (raw type, record offset and scale) |
|---|---|---|
| `Tension_Totale_volt` | sensor V | DATA u16 @234 /100, primary second voltage register; @150 u32 mV also independently observed |
| `Courant_total` | sensor A | DATA i32 @158 /1000 |
| `Puissance_Totale` | sensor W | DATA u32 @154 /1000, reported magnitude |
| `SOC_pourcentage`, `SOH_pourcentage` | sensor % | DATA u8 @173, @190, omit >100 |
| `Capacite_restante`, `Capacite_batterie` | sensor Ah | DATA i32 @174 and u32 @178 /1000 |
| `Nombre_Cycle`, `Cycle_Capacite` | sensor count, Ah | DATA u32 @182 and @186 /1000 for capacity |
| `Total_runtime` | sensor s | DATA u32 @194 |
| `Mos_temp`, `Sonde_1_temp`, `Sonde_2_temp` | sensor °C | DATA i16 @144,162,164 /10; mask @214 bits0–2 |
| `Sonde_3_temp`, `Sonde_4_temp` | sensor °C | DATA i16 @258,256 /10; mask bits5,4 — physical BLE presentation, see below |
| `Balance_courant` | sensor A | DATA i16 @170 /1000 |
| `Balance_Action` | binary_sensor | DATA u8 @172, 0 off, 1/2 active per primary doc; 100 unknown, other values unavailable |
| `Switch_Charge`, `Switch_Decharge` | binary_sensor | DATA u8 @198,199, only exact 0/1 |
| `Switch_Balance` | binary_sensor | SETUP u32 @126 BalanEN, verified 16 cell count @114 and fresh address-specific SETUP; no DATA @200 guess |
| `Heating` | binary_sensor | DATA u8 @215, only 0/1 |
| `Heating_Current` | sensor A | DATA i16 @236 /1000 |
| `charge_status_time`, `charge_status` | sensor s / code | Default **unavailable**; experimental `jk02_32s_candidate`: DATA u16 @278 seconds, u8 @280 stage 0/1/2, timer ≤65530; no fallback zero |
| `Cell_1_volt`…`Cell_16_volt` | 16 sensors V | DATA u16 @6+2·(i−1) /1000 |
| `Cell_1_ohm`…`Cell_16_ohm` | 16 sensors Ω | DATA u16 @80+2·(i−1) /1000; reported wire resistance, not configured compensation/DCIR; omit invalid sentinel/absent cell |
| `cell_count_used` | sensor count | 16 only when presence mask @70 valid; SETUP separately checked |
| `cell_voltage_average`, `cell_voltage_delta`, `cell_voltage_min_value`, `cell_voltage_max_value` | 4 sensors V | calculated from complete valid 16-cell set |
| `cell_voltage_min_number`, `cell_voltage_max_number` | 2 sensors count | first tied min/max indexes, 1-based; omit if cell set incomplete |
| `diag_reason`, `diag_last_data_at`, `diag_last_data_age` | 3 sensors text/UTC/s | actual read-only observation, not generated BMS data; UTC only if clock valid |

## Independent checks and intentional differences

- All public regression fixtures are synthetic. Firmware-specific mapping,
  physical probe numbering and cross-transport agreement require independent
  verification. The physical probe presentation differs from canonical
  register numbering; retain compatibility until synchronized observations
  justify a migration.
- `Switch_Balance` uses only valid, matching, fresh SETUP rather than an
  undocumented DATA position. No active queries or writes.
- `Balance_Action` accepts only manufacturer-defined 0/1/2. Unknown values
  remain unavailable.

- `charge_status_time` and `charge_status`: primary manufacturer V1.1 DATA
  description ends before @278/@280. Independent experiment on a physical
  JK-PB2A16S20P HW19A FW19.30 reports matching RS485 Modbus `0x1310` timer and
  `0x1312` stage, verified simultaneously against BLE JK02 frame 0x02; see
  [thebitrock, charge-stage observations §2.5/2.6](https://github.com/thebitrock/jkbms/blob/main/docs/charging-and-soc.md#25-how-to-read-the-stage).
  The separately documented [Syssi JK02_32S BLE protocol map](https://github.com/syssi/esphome-jk-bms/blob/main/docs/protocol-design-ble.md)
  corroborates the candidate timer and stage byte positions, and the BLE
  probe-3 presentation as @258. We used reported protocol facts, not any
  upstream parser code. Our passive DATA record has the same observed +6
  byte mapping from manufacturer 0x1200 page; the candidate locations align
  arithmetically with `0x1310/0x1312`. Nonzero stage transitions and timer
  behavior on FW15.41 are not independently validated.
  Therefore default `charge_stage_profile: disabled` preserves the two
  existing IDs but leaves them unavailable. The explicitly approved **isolated
  bench only** `jk02_32s_candidate` exposes actual validated candidate bytes
  (0=Bulk, 1=Absorption, 2=Float; timer max 65530; Bulk timer emitted only if
  zero; reject unknown codes or invalid timing without substituting values).
  Both modes tested: 264 definitions; 256 meaningful synthetic scalar state
  topics default, 264 in candidate mode.
  This is not a verified FW15 transition, calibration or general FW claim.
  Need synchronized natural stage changes/elapsed time and reset against BLE
  or applicable manufacturer docs before production use or retiring old addon.
  No active query, no charge-setting modification and no phase forced for tests.

## Next

Read-only full model/HW/FW and setting discovery for all packs, per-field unit,
scale, documented range and supported profiles, then (separate future stage)
independent opt-in write controller, still disabled. See [CONTROL-FUTURE.md](CONTROL-FUTURE.md).
