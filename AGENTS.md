# GASZU direct firmware experiment — 0.1.3

- This is public test source, an offline prototype, not a release or installation candidate. No
  live changes, OTA, BMS commands, or second master without explicit user
  authorization; this project is strictly RX only. Preserve existing master.
- Keep independently verified wire facts separate from adapter and transport.
  No copying upstream decoder/paid code, no blanket MIT claim without reviewed
  provenance for all parts. MIT file headers cover original adapter/test code
  only; wire profile remains under review. Existing app licensing/history is
  preserved separately.
- Keep original YAML and migration/rollback documentation. Confirm exact
  device revision and GPIO before changes. No guesses: unsupported fields,
  addresses or malformed frames stay unavailable. No fake zero. Device IDs
  are stable and isolated; migrate existing IDs only under an approved plan.
- Source comments explain checksum coverage, timestamps, address matching,
  field types, MQTT reconnect and availability. Keep docs, version and tests
  synchronized. Save SHA-256 per file; never auto-rewrite digests during build.
- Never commit raw captures, secrets, private logs/data, compiled artifacts,
  local configs or identifiers. Only synthetic tests may be redistributed.
- Validate pinned ESPHome config including negative TX/flow tests, strict
  host C++ replay, actual target firmware compilation, separate bench/reset
  and hardware test before approval to run. No certification claims.

- Po pełnej zgodności istniejących 66 encji na każdy magazyn wdrażamy wyłącznie
  pasywny odczyt pełnych nastaw, modelu/HW/FW i jawnych jednostek, udokumentowanych
  zakresów oraz dostępności na danym FW. Brak danych lub zakresu oznacza brak
  informacji, nigdy domysł. Osobny kontekst i świeżość SETUP, żadnych aktywnych
  zapytań na RS485-2. Warstwa zapisu osobna, domyślnie wyłączona, przyszły etap.

- Candidate charge-stage profile: default disabled. Explicit bench-only opt-in is
  allowed for observation of actual bytes, never synthetic values in live MQTT.
  Prior FW19 evidence and FW15 baseline do not prove FW15 stage transitions.

- Branding: use the approved GASZU Royal gold wreath emblem from `assets/branding/`
  unchanged. SVG master and PNG must match the universal asset; keep them visible
  in README. Product version is plain SemVer, declared in ESPHome project metadata,
  discovery sw_version, README, changelog, and versions manifest. Version each
  changed file; do not make a release, flash an ESP32, or retire the old addon
  until explicit authorization and verified tests.

- SETUP and DATA independently timestamped/fresh, embedded SETUP address must
  match request/ACK. Expose only documented selected 16S fields within record
  bounds. Read-only diagnostics with per-field availability, no phantom devices
  from SETUP alone. Keep 63 SETUP/70 DATA extension facts and excluded ranges
  in SETTINGS.md; preserve existing 66 identities and profile gating.

- Register catalog is documentary only, independently compiled from manufacturers’
  technical facts. Keep model/FW and transport evidence separate; preserve
  source citations, do not redistribute source PDFs or private captures.

- Device display names are exactly `JK-BMS <address>`. Never add bridge ID to
  display name; preserve namespaced device identifiers and unique IDs.
  Namespace migration requires verified exclusivity and acceptance; no global
  purge or automatic device deletion.

- Entity suggestions default `jkbms_bms_<address>_<field>`, optional validated
  `entity_id_prefix`. Technical bridge ID and all unique IDs/device
  identifiers/discovery topics are never shortened. Existing registry IDs only
  via reviewed collision-free rename, not deletion or auto-recreation. Private
  registry exports and plans (`*.local.json`) never enter source.

- English HA entity labels and English public entity ID suffixes only. Preserve legacy MQTT transport/unique IDs; publish precision matching actual decoded decimals, especially 3 decimals for cell voltage. Verify all 808 suggestions and existing registry compatibility.

- Match Syssi field suffix and English label for verified equivalent measurement/register and unit. Different quantities (reported magnitude vs calculated signed power, rounded vs precise voltage, settings vs operating status) retain distinct English suffixes. Document the complete mapping and keep read-only MQTT transport IDs unchanged.
