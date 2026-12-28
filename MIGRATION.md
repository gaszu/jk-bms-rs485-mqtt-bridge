# Entity-ID migration (review only, no actions performed)

## Exact naming contract 0.1.3

Display device name remains `JK-BMS <address>`. New HA entity suggestions use
**`jkbms_bms_<address>_<field>`**, e.g.
`binary_sensor.jkbms_bms_1_balancing`, for all 202 definitions per addressed
pack (808 for four). This applies to `object_id` and `default_entity_id` in MQTT
Discovery payloads. The device identifier, `unique_id`, scalar state topic,
availability and Discovery **topic** keep the technical bridge ID, unchanged.
Do not change `bridge_id` to an old publisher identity. A firmware update alone
cannot rename the existing HA entity registry ID when `unique_id` is present.
[Official MQTT integration](https://www.home-assistant.io/integrations/mqtt/)
and [MQTT sensor default_entity_id documentation](https://www.home-assistant.io/integrations/sensor.mqtt/)
explain the distinction. Existing entity identity is retained by design.

[Complete Syssi-compatible English mapping](SYSSI-NAMING.md). The migration permits an exact old namespaced ID or prior 0.1.2 short ID, never arbitrary IDs. Review the current Recorder and consumer references.

Single-bus default is `entity_id_prefix: jkbms`. Multiple buses sharing BMS
addresses can choose a distinct **entity prefix** (`jkbms_garage`, etc.) so new
HA IDs don't collide. This optional prefix never changes device/discovery IDs
or topics. If two buses use the default simultaneously, HA may suffix colliding
ID suggestions, but physical MQTT identities stay distinct. User-customized
registry IDs are not silently reset.

## Non-destructive registry rename for already discovered entities

The supported approach is to rename each **existing registry entry** while
preserving its MQTT `unique_id` and device identifier. No deletion, recreation,
retained config cleanup, namespace change or global MQTT/Recorder purge.
Actual 2026.12.3 HA Core uses admin-only `config/entity_registry/update` with
`entity_id` and `new_entity_id` ([pinned source](https://github.com/home-assistant/core/blob/2026.12.3/homeassistant/components/config/entity_registry.py)).
The Recorder listens to registry rename events and updates state metadata and
statistics ID ([pinned source](https://github.com/home-assistant/core/blob/2026.12.3/homeassistant/components/recorder/entity_registry.py));
if destination metadata already exists it can reject history migration and
log a warning. Thus no unconditional claim of history continuity—preflight
and verify actual history/statistics. Do not edit `.storage` while HA runs.

1. Keep current bridge namespace and working firmware/config for rollback; prior
   unrelated publisher stays stopped. Inventory exact device/unique ID mapping,
   full HA entity registry, active states and Recorder history/statistic IDs for
   every target, plus dashboard/automations/scripts/templates/EMS references.
   Create an authorized HA + database/config backup before any registry update.
2. Export the entity registry locally, never commit it. Optional separate list
   of reserved IDs from active states and read-only Recorder metadata preflight.
   Run the included *offline-only* deterministic mapper (no server connection,
   no credentials, no writes):

```sh
python3 tools/plan_entity_ids.py registry.local.json \
  --bridge-id '<existing-bridge-id>' --addresses 1 2 3 4 \
  --prefix jkbms --reserved-ids occupied.local.json > rename-plan.local.json
```

   All 808 expected unique IDs must match one MQTT entry and correct domain.
   Report all missing/duplicate or occupied target IDs; no forced suffixes or
   deletes. Reserved IDs should include destination Recorder metadata even when
   no current registry owner exists. `preflight_registry_only` is not migration
   approval and does not prove Recorder target free. Review inverse mapping.
3. After separate explicit authorization, rename **one** low-risk sensor via
   HA UI/API, using its current exact `entity_id` and planned `new_entity_id`
   only. Verify same `unique_id`/device, history/statistics continuity and data.
   Stop on warning/error, don't overwrite occupied IDs. Then do small reviewed
   batches, verify each and maintain completion/rollback log. Update dependent
   templates/scripts/automations/dashboards/EMS configuration explicitly;
   [HA docs](https://www.home-assistant.io/docs/configuration/customizing-entities/)
   note references using old entity IDs need updating. No automatic rewriting
   of unrelated configuration. Validate all 808 target IDs after migration.
4. If any target conflicts, keep old entry intact and report. Never delete or
   purge to make a target fit. Any cleanup/rediscovery requires specific separate
   authorization and a backup; recreation is less safe for history. Do not
   delete old MQTT retained discovery to fix a name. Reverse registry renames
   only after checking destination and Recorder metadata are still free, using
   the logged inverse mapping; do not assume reversal cannot conflict.

This plan is local review, not an actual rename or user authorization for writes.

## Timestamp diagnosis (read-only)

The official [ESPHome SNTP docs](https://esphome.io/components/time/sntp/)
require DNS for hostname NTP on manual IP, or the use of numeric NTP server
addresses. [Wi-Fi manual IP](https://www.esphome.io/components/wifi/#manual-ips)
allows optional `dns1`/`dns2`. In a static-IP configuration lacking DNS, hostname
resolution is plausible, not verified. Numeric NTP requires no DNS; check
UDP/123 reachability or wrong/unreachable NTP server instead. Inspect actual
`ntp_server` type and ESPHome SNTP logs without disclosing secrets. Proposal
(only if resolver verified):

```yaml
wifi:
  manual_ip:
    # retain actual static_ip, gateway, subnet; optional confirmed resolver
    # dns1: !secret dns_server
```

No network/secret values changed. Missing UTC timestamps with fresh DATA/SETUP
and monotonic age is compatible with unsynchronized clock; do not invent dates.

## Optional supervised live registry tool (review first)

`tools/ha_registry_rename.py` is a standalone utility; it uses only official
HA WebSocket authentication, `config/entity_registry/list` and, with explicit
`--apply`, `config/entity_registry/update`. It is not executed by firmware or
CI. In an existing authorized HA app/terminal environment the official
[Supervisor Core proxy](https://contributors.home-assistant.io/apps/guides/communication/#home-assistant-core)
uses `ws://supervisor/core/websocket` with the already available
`SUPERVISOR_TOKEN`; do not extract, print, store or grant additional permissions.
Alternatively provide an explicitly authorized HA user access token through
`HA_ACCESS_TOKEN` and TLS `--url wss://<host>/api/websocket`. Never supply the
token as a command argument or embed it in a URL. Requires Python3 and a
compatible `websockets` sync client (tested API 16.0). If unavailable, use an
authorized environment with the dependency, not a permission workaround.

First run default read-only, with all four **actual HA registry device IDs**:

```sh
python3 tools/ha_registry_rename.py --bridge-id '<existing-bridge-id>' \
  --device 1=<actual-ha-device-id> 2=<actual-ha-device-id> 3=<actual-ha-device-id> 4=<actual-ha-device-id> \
  --manifest /private/path/rename.local.json
```

The placeholders above must be replaced with actual IDs. A local manifest
(mode 0600) is created only on full pass, containing the exact 808 old/new
IDs, unique IDs, parent device IDs and stable HA registry entry IDs, not user
credentials/state values. Existing manually renamed IDs or missing, duplicate,
unexpected matching fields, incorrect device IDs and occupied targets block
all operations. The tool does not read Recorder storage or other services;
provide optional `--reserved-ids` JSON list from separate authorized read-only
state/Recorder preflight. Backup, references and destination history must be
reviewed outside the tool. A dry-run does not authorize applying changes.

After explicit user authorization and verified backup/metadata/dependency
review, repeat the same command with `--apply --ack-backup-recorder-reviewed
--limit 1` for the pilot. Verify history/stats manually. Then repeat without
`--limit` to process the remaining exact entries. It validates saved manifest
integrity/identity, runs one rename at a time (>=0.15s between each), and re-reads
the entire registry after each successful operation to verify stable internal ID,
unique ID, device identity and exact target. On first failure or uncertainty it
stops, retains a private journal and does not retry blindly. Rerunning dry-run
recognizes already renamed entries; a resumed apply operates only on pending
exact source IDs. Private manifest gives old/new reverse mapping for a separately
reviewed rollback; no automated reversal or entity deletion. No raw registry
records or actual credentials are published. Synthetic fake HA tests exercise
all 808 entries, collision, partial resume and uncertainty; no live tests by
the firmware development process.

### Recorder collision evidence before acknowledgement

Pinned Core 2026.12.3 [`recorder/list_statistic_ids`](https://github.com/home-assistant/core/blob/2026.12.3/homeassistant/components/recorder/websocket_api.py)
accepts optional `statistic_type` (`sum` or `mean`) only, **no list of target
IDs filter**. One read-only call without that filter returns available statistics
metadata; compare to the 808 target IDs locally, include any occupied destination
in `--reserved-ids`. This is metadata, not historic values or all state records.

The official [`history/history_during_period`](https://github.com/home-assistant/core/blob/2026.12.3/homeassistant/components/history/websocket_api.py)
accepts `entity_ids`, `start_time`, `end_time`, `include_start_time_state`,
`significant_changes_only`, `minimal_response`, `no_attributes`. A short chosen
period with exact target IDs and start state included can reveal historical
use; an empty response is **not proof** of absent metadata (old/purged rows,
permission filtering or no events in range). Do not perform a full history
scan or repeatedly fetch large histories merely to preflight names.

Where an already authorized database read-only path exists, the precise
low-load check is exact indexed metadata lookups for destination IDs,
`SELECT entity_id FROM states_meta WHERE entity_id IN (...)` and
`SELECT statistic_id FROM statistics_meta WHERE statistic_id IN (...)`, with
bound target strings, no `states` table scan, no edits, deletes or DB writes.
The [pinned Recorder schema](https://github.com/home-assistant/core/blob/2026.12.3/homeassistant/components/recorder/db_schema.py)
defines a unique indexed `states_meta.entity_id`. Do not obtain database
credentials, change permissions, or substitute destructive SQL for rename.
If a destination metadata row exists—even if no recorded state values remain—
the Recorder may reject moving the prior metadata/history. Report the conflict
and keep the original ID. A registry mapping manifest is **not** a Recorder
backup; a separate valid HA/Recorder DB backup is required. Review this evidence
and downstream references before the operator's `--ack-backup-recorder-reviewed`.
The migration tool itself intentionally calls only registry list/update and
never queries/changes Recorder, nor assumes the additional checks are complete.
