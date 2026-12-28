# Migrate identity only after acceptance (no actions performed)

## Device names vs identifiers

Display names are exactly `JK-BMS 1`, `JK-BMS 2`, … based on the addressed
pack, independent of the bridge ID. Existing `device.identifiers`, every
`unique_id`, scalar state topic and MQTT Discovery config topic remain unchanged
for **the same bridge ID**. Multiple physical buses can show the same short
name but have distinct namespaced IDs; use HA areas or a user-specific display
name to distinguish them. HA may preserve `name_by_user` if a device was manually
renamed; do not overwrite user customizations without separate agreement.

## Scope and preconditions

Migration from isolated proof namespace to prior production namespace is a
separate operation from the name change. Keep former HA add-on stopped and
preserve its configuration / original firmware / entity registry / MQTT discovery
metadata. Confirm old bridge ID and identity mode (`legacy_ids: false` required
for this firmware's namespaced compatibility contract). Verify existing consumers
(EMS/dashboard/automation/Recorder) and all relevant exact IDs; do not infer them
from display names. Ensure actual NTP/UTC diagnostics and physical master behavior
are confirmed; decide explicitly whether to wait for phase transitions or accept
the two unavailable stage/time fields per pack in default production mode.
No automatic activation of the experimental candidate in production.

## Proposed transition sequence (requires separate approval)

1. Inventory source and target identities/config topics; save rollback (old
   firmware and working config, broker discovery ownership and HA device/entity
   registry). Keep existing history; never run global MQTT purge or Recorder purge.
2. Stop the old publisher and verify it no longer sends MQTT/discovery. Ensure
   **one publisher only** for any production namespace. Preserve YamBMS master,
   never stop or alter its communication. Do not start a second gateway client.
3. After separate explicit authorization, change only `bridge_id` in the direct
   ESPHome draft to the known former bridge ID, keeping address and component
   field keys. The new firmware then emits equivalent `jkbms_<old-id>_bms_<n>_<key>`
   IDs, existing device identifiers and scalar/discovery topics. All new settings
   and diagnostic keys add new entities under the same devices; original 66
   definitions per pack retain identity. Validate and compile, then approved OTA.
4. Check existing entity IDs, device mapping, dashboard/EMS references, values,
   timestamps and independent DATA/SETUP freshness. Same unique ID can allow HA
   to reuse a registry entry, not guarantee history in every prior configuration.
   Verify actual history continuity before any cleanup. No forced BMS transitions.
5. Keep bench devices and old retained topics until accepted. They may become
   unavailable, which is not an error. Only later, after separate cleanup approval,
   remove precisely identified stale bench discovery topics or unused entries.
   Never remove production registry entries or global MQTT discovery state.

**Rollback:** stop/disconnect direct publisher before reusing prior namespace;
restore old working firmware/config/publisher and verify its original data.
For a UI-only name correction, no namespace change is needed at all.

## Timestamp diagnosis (read-only)

The ESPHome [SNTP docs](https://esphome.io/components/time/sntp/) specifically
require DNS configured for hostname NTP on manual IP, or the use of numeric NTP
server addresses. [Wi-Fi manual IP](https://esphome.io/components/wifi/#manual-ips)
allows optional `dns1`/`dns2`. For an original static-IP configuration lacking
DNS, hostname resolution is a plausible cause of absent UTC timestamps, not a
verified diagnosis. A numeric NTP destination needs no DNS, so UDP/123 reachability
or a bad/unavailable NTP server could instead be the issue. Verify the actual
private `ntp_server` value type and device SNTP log without disclosing secrets.
Use a verified reachable internal IP for NTP or a verified DNS resolver:

```yaml
wifi:
  manual_ip:
    # retain actual static_ip, gateway, subnet; only if confirmed:
    # dns1: !secret dns_server
    # dns2: !secret dns_server_backup
```

This is a proposal, not applied change. If only DATA/SETUP timestamps fail while
monotonic age and measurements are fresh, that is consistent with unsynchronized
UTC rather than RS485 failure. Preserve unavailable timestamps until clock
becomes valid; never synthesize them from stale measurements.
