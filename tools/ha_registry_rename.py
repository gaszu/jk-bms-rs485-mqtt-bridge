#!/usr/bin/env python3
"""Exact GASZU 0.1.3 HA registry rename; default read-only. No deletions."""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse

SUPERVISOR_WS = "ws://supervisor/core/websocket"
VERSION = "0.1.3"
# Exact 202-field metadata contract generated from the tested firmware interface.
CONTRACT = [('balance_action', 'binary_sensor'), ('balance_courant', 'sensor'), ('capacite_batterie', 'sensor'), ('capacite_restante', 'sensor'), ('cell_10_ohm', 'sensor'), ('cell_10_volt', 'sensor'), ('cell_11_ohm', 'sensor'), ('cell_11_volt', 'sensor'), ('cell_12_ohm', 'sensor'), ('cell_12_volt', 'sensor'), ('cell_13_ohm', 'sensor'), ('cell_13_volt', 'sensor'), ('cell_14_ohm', 'sensor'), ('cell_14_volt', 'sensor'), ('cell_15_ohm', 'sensor'), ('cell_15_volt', 'sensor'), ('cell_16_ohm', 'sensor'), ('cell_16_volt', 'sensor'), ('cell_1_ohm', 'sensor'), ('cell_1_volt', 'sensor'), ('cell_2_ohm', 'sensor'), ('cell_2_volt', 'sensor'), ('cell_3_ohm', 'sensor'), ('cell_3_volt', 'sensor'), ('cell_4_ohm', 'sensor'), ('cell_4_volt', 'sensor'), ('cell_5_ohm', 'sensor'), ('cell_5_volt', 'sensor'), ('cell_6_ohm', 'sensor'), ('cell_6_volt', 'sensor'), ('cell_7_ohm', 'sensor'), ('cell_7_volt', 'sensor'), ('cell_8_ohm', 'sensor'), ('cell_8_volt', 'sensor'), ('cell_9_ohm', 'sensor'), ('cell_9_volt', 'sensor'), ('cell_count_used', 'sensor'), ('cell_voltage_average', 'sensor'), ('cell_voltage_delta', 'sensor'), ('cell_voltage_max_number', 'sensor'), ('cell_voltage_max_value', 'sensor'), ('cell_voltage_min_number', 'sensor'), ('cell_voltage_min_value', 'sensor'), ('charge_status', 'sensor'), ('charge_status_time', 'sensor'), ('courant_total', 'sensor'), ('cycle_capacite', 'sensor'), ('data_alarm_authorization_password', 'binary_sensor'), ('data_alarm_battery_overtemperature', 'binary_sensor'), ('data_alarm_cell_overvoltage', 'binary_sensor'), ('data_alarm_cell_quantity', 'binary_sensor'), ('data_alarm_cell_undervoltage', 'binary_sensor'), ('data_alarm_charge_mos', 'binary_sensor'), ('data_alarm_charge_overcurrent', 'binary_sensor'), ('data_alarm_charge_overtemperature', 'binary_sensor'), ('data_alarm_charge_short_circuit', 'binary_sensor'), ('data_alarm_charge_undertemperature', 'binary_sensor'), ('data_alarm_current_sensor', 'binary_sensor'), ('data_alarm_discharge_enable_failed', 'binary_sensor'), ('data_alarm_discharge_mos', 'binary_sensor'), ('data_alarm_discharge_overcurrent', 'binary_sensor'), ('data_alarm_discharge_overtemperature', 'binary_sensor'), ('data_alarm_discharge_short_circuit', 'binary_sensor'), ('data_alarm_gps_disconnect', 'binary_sensor'), ('data_alarm_internal_communication', 'binary_sensor'), ('data_alarm_mask', 'sensor'), ('data_alarm_mos_overtemperature', 'binary_sensor'), ('data_alarm_pack_overvoltage', 'binary_sensor'), ('data_alarm_pack_undervoltage', 'binary_sensor'), ('data_alarm_wire_resistance', 'binary_sensor'), ('data_balance_state', 'sensor'), ('data_cell_10_wire_alarm', 'binary_sensor'), ('data_cell_11_wire_alarm', 'binary_sensor'), ('data_cell_12_wire_alarm', 'binary_sensor'), ('data_cell_13_wire_alarm', 'binary_sensor'), ('data_cell_14_wire_alarm', 'binary_sensor'), ('data_cell_15_wire_alarm', 'binary_sensor'), ('data_cell_16_wire_alarm', 'binary_sensor'), ('data_cell_1_wire_alarm', 'binary_sensor'), ('data_cell_2_wire_alarm', 'binary_sensor'), ('data_cell_3_wire_alarm', 'binary_sensor'), ('data_cell_4_wire_alarm', 'binary_sensor'), ('data_cell_5_wire_alarm', 'binary_sensor'), ('data_cell_6_wire_alarm', 'binary_sensor'), ('data_cell_7_wire_alarm', 'binary_sensor'), ('data_cell_8_wire_alarm', 'binary_sensor'), ('data_cell_9_wire_alarm', 'binary_sensor'), ('data_cell_overvoltage_recovery', 'sensor'), ('data_cell_presence_mask', 'sensor'), ('data_cell_undervoltage_recovery', 'sensor'), ('data_charge_current_sensor_voltage', 'sensor'), ('data_charge_overcurrent_recovery', 'sensor'), ('data_charge_short_circuit_recovery', 'sensor'), ('data_charger_plugged', 'binary_sensor'), ('data_discharge_current_sensor_voltage', 'sensor'), ('data_discharge_overcurrent_recovery', 'sensor'), ('data_discharge_short_circuit_recovery', 'sensor'), ('data_emergency_timer', 'sensor'), ('data_manufacturer_tempbat3', 'sensor'), ('data_pack_voltage_precise', 'sensor'), ('data_parallel_module_status', 'binary_sensor'), ('data_precharge', 'binary_sensor'), ('data_reported_cell_average', 'sensor'), ('data_reported_cell_delta', 'sensor'), ('data_rtc_ticks_raw', 'sensor'), ('data_sleep_entry_time', 'sensor'), ('data_system_run_ticks', 'sensor'), ('data_temp_presence_0', 'binary_sensor'), ('data_temp_presence_1', 'binary_sensor'), ('data_temp_presence_2', 'binary_sensor'), ('data_temp_presence_3', 'binary_sensor'), ('data_temp_presence_4', 'binary_sensor'), ('data_temp_presence_5', 'binary_sensor'), ('data_temperature_presence_mask', 'sensor'), ('data_user_alarm2_mask', 'sensor'), ('data_user_alarm_mask', 'sensor'), ('data_wire_alarm_mask', 'sensor'), ('diag_last_data_age', 'sensor'), ('diag_last_data_at', 'sensor'), ('diag_reason', 'sensor'), ('heating', 'binary_sensor'), ('heating_current', 'sensor'), ('mos_temp', 'sensor'), ('nombre_cycle', 'sensor'), ('puissance_totale', 'sensor'), ('setting_balanen', 'binary_sensor'), ('setting_batchargeen', 'binary_sensor'), ('setting_batdischargeen', 'binary_sensor'), ('setting_capbatcell', 'sensor'), ('setting_cellconwireres0', 'sensor'), ('setting_cellconwireres1', 'sensor'), ('setting_cellconwireres10', 'sensor'), ('setting_cellconwireres11', 'sensor'), ('setting_cellconwireres12', 'sensor'), ('setting_cellconwireres13', 'sensor'), ('setting_cellconwireres14', 'sensor'), ('setting_cellconwireres15', 'sensor'), ('setting_cellconwireres2', 'sensor'), ('setting_cellconwireres3', 'sensor'), ('setting_cellconwireres4', 'sensor'), ('setting_cellconwireres5', 'sensor'), ('setting_cellconwireres6', 'sensor'), ('setting_cellconwireres7', 'sensor'), ('setting_cellconwireres8', 'sensor'), ('setting_cellconwireres9', 'sensor'), ('setting_cellcount', 'sensor'), ('setting_chargingfloatmode', 'binary_sensor'), ('setting_curbalanmax', 'sensor'), ('setting_curbatcoc', 'sensor'), ('setting_curbatdcoc', 'sensor'), ('setting_devaddr', 'sensor'), ('setting_diag_last_setup_age', 'sensor'), ('setting_diag_last_setup_at', 'sensor'), ('setting_diag_reason', 'sensor'), ('setting_disable_temp_sensor', 'binary_sensor'), ('setting_disablepclmodule', 'binary_sensor'), ('setting_gps_heartbeat', 'binary_sensor'), ('setting_heaten', 'binary_sensor'), ('setting_lcd_always_on', 'binary_sensor'), ('setting_port_switch', 'sensor'), ('setting_scpdelay', 'sensor'), ('setting_smartsleep', 'binary_sensor'), ('setting_special_charger', 'binary_sensor'), ('setting_timbatcocpdly', 'sensor'), ('setting_timbatcocprdly', 'sensor'), ('setting_timbatdcocpdly', 'sensor'), ('setting_timbatdcocprdly', 'sensor'), ('setting_timbatscprdly', 'sensor'), ('setting_timedstoreddata', 'binary_sensor'), ('setting_timprodischarge', 'sensor'), ('setting_timsmartsleep', 'sensor'), ('setting_tmpbatcot', 'sensor'), ('setting_tmpbatcotpr', 'sensor'), ('setting_tmpbatcut', 'sensor'), ('setting_tmpbatcutpr', 'sensor'), ('setting_tmpbatdcot', 'sensor'), ('setting_tmpbatdcotpr', 'sensor'), ('setting_tmpmosot', 'sensor'), ('setting_tmpmosotpr', 'sensor'), ('setting_volbalantrig', 'sensor'), ('setting_volcellov', 'sensor'), ('setting_volcellovpr', 'sensor'), ('setting_volcellrcv', 'sensor'), ('setting_volcellrfv', 'sensor'), ('setting_volcelluv', 'sensor'), ('setting_volcelluvpr', 'sensor'), ('setting_volsmartsleep', 'sensor'), ('setting_volsoc0_pct', 'sensor'), ('setting_volsoc100_pct', 'sensor'), ('setting_volstartbalan', 'sensor'), ('setting_volsyspwroff', 'sensor'), ('soc_pourcentage', 'sensor'), ('soh_pourcentage', 'sensor'), ('sonde_1_temp', 'sensor'), ('sonde_2_temp', 'sensor'), ('sonde_3_temp', 'sensor'), ('sonde_4_temp', 'sensor'), ('switch_balance', 'binary_sensor'), ('switch_charge', 'binary_sensor'), ('switch_decharge', 'binary_sensor'), ('tension_totale_volt', 'sensor'), ('total_runtime', 'sensor')]

ENGLISH_NAMES = {'tension_totale_volt': 'total_voltage_rounded', 'courant_total': 'current', 'soc_pourcentage': 'state_of_charge', 'puissance_totale': 'reported_power_magnitude', 'soh_pourcentage': 'state_of_health', 'capacite_restante': 'capacity_remaining', 'capacite_batterie': 'full_charge_capacity', 'nombre_cycle': 'charging_cycles', 'cycle_capacite': 'total_charging_cycle_capacity', 'sonde_1_temp': 'temperature_sensor_1', 'sonde_2_temp': 'temperature_sensor_2', 'sonde_3_temp': 'temperature_sensor_3', 'sonde_4_temp': 'temperature_sensor_4', 'balance_courant': 'balancing_current', 'switch_decharge': 'discharging', 'balance_action': 'balancing', 'switch_charge': 'charging', 'switch_balance': 'balancer', 'mos_temp': 'mosfet_temperature', 'cell_voltage_min_value': 'min_cell_voltage', 'cell_voltage_max_value': 'max_cell_voltage', 'cell_voltage_delta': 'delta_cell_voltage', 'cell_voltage_average': 'average_cell_voltage', 'cell_voltage_min_number': 'min_voltage_cell', 'cell_voltage_max_number': 'max_voltage_cell', 'charge_status': 'charge_status_id', 'charge_status_time': 'charge_status_time_elapsed', 'data_pack_voltage_precise': 'total_voltage', 'data_balance_state': 'balancer_status_bitmask', 'data_precharge': 'precharging', 'data_parallel_module_status': 'pcl_module', 'data_charger_plugged': 'charger_plugged', 'data_emergency_timer': 'emergency_time_countdown', 'data_sleep_entry_time': 'smart_sleep_countdown', 'data_discharge_overcurrent_recovery': 'discharge_overcurrent_protection_recovery_countdown', 'data_discharge_short_circuit_recovery': 'discharge_short_circuit_protection_recovery_countdown', 'data_charge_overcurrent_recovery': 'charge_overcurrent_protection_recovery_countdown', 'data_charge_short_circuit_recovery': 'charge_short_circuit_protection_recovery_countdown', 'data_cell_undervoltage_recovery': 'cell_undervoltage_protection_recovery_countdown', 'data_cell_overvoltage_recovery': 'cell_overvoltage_protection_recovery_countdown', 'cell_1_volt': 'cell_voltage_1', 'cell_2_volt': 'cell_voltage_2', 'cell_3_volt': 'cell_voltage_3', 'cell_4_volt': 'cell_voltage_4', 'cell_5_volt': 'cell_voltage_5', 'cell_6_volt': 'cell_voltage_6', 'cell_7_volt': 'cell_voltage_7', 'cell_8_volt': 'cell_voltage_8', 'cell_9_volt': 'cell_voltage_9', 'cell_10_volt': 'cell_voltage_10', 'cell_11_volt': 'cell_voltage_11', 'cell_12_volt': 'cell_voltage_12', 'cell_13_volt': 'cell_voltage_13', 'cell_14_volt': 'cell_voltage_14', 'cell_15_volt': 'cell_voltage_15', 'cell_16_volt': 'cell_voltage_16', 'cell_1_ohm': 'cell_resistance_1', 'cell_2_ohm': 'cell_resistance_2', 'cell_3_ohm': 'cell_resistance_3', 'cell_4_ohm': 'cell_resistance_4', 'cell_5_ohm': 'cell_resistance_5', 'cell_6_ohm': 'cell_resistance_6', 'cell_7_ohm': 'cell_resistance_7', 'cell_8_ohm': 'cell_resistance_8', 'cell_9_ohm': 'cell_resistance_9', 'cell_10_ohm': 'cell_resistance_10', 'cell_11_ohm': 'cell_resistance_11', 'cell_12_ohm': 'cell_resistance_12', 'cell_13_ohm': 'cell_resistance_13', 'cell_14_ohm': 'cell_resistance_14', 'cell_15_ohm': 'cell_resistance_15', 'cell_16_ohm': 'cell_resistance_16', 'setting_cellconwireres0': 'cell_wire_compensation_1', 'setting_cellconwireres1': 'cell_wire_compensation_2', 'setting_cellconwireres2': 'cell_wire_compensation_3', 'setting_cellconwireres3': 'cell_wire_compensation_4', 'setting_cellconwireres4': 'cell_wire_compensation_5', 'setting_cellconwireres5': 'cell_wire_compensation_6', 'setting_cellconwireres6': 'cell_wire_compensation_7', 'setting_cellconwireres7': 'cell_wire_compensation_8', 'setting_cellconwireres8': 'cell_wire_compensation_9', 'setting_cellconwireres9': 'cell_wire_compensation_10', 'setting_cellconwireres10': 'cell_wire_compensation_11', 'setting_cellconwireres11': 'cell_wire_compensation_12', 'setting_cellconwireres12': 'cell_wire_compensation_13', 'setting_cellconwireres13': 'cell_wire_compensation_14', 'setting_cellconwireres14': 'cell_wire_compensation_15', 'setting_cellconwireres15': 'cell_wire_compensation_16', 'setting_volsmartsleep': 'smart_sleep_voltage', 'setting_volcelluv': 'cell_voltage_undervoltage_protection', 'setting_volcelluvpr': 'cell_voltage_undervoltage_recovery', 'setting_volcellov': 'cell_voltage_overvoltage_protection', 'setting_volcellovpr': 'cell_voltage_overvoltage_recovery', 'setting_volbalantrig': 'balance_trigger_voltage', 'setting_volsoc100_pct': 'cell_soc100_voltage', 'setting_volsoc0_pct': 'cell_soc0_voltage', 'setting_volcellrcv': 'cell_request_charge_voltage', 'setting_volcellrfv': 'cell_request_float_voltage', 'setting_volsyspwroff': 'power_off_voltage', 'setting_curbatcoc': 'max_charge_current', 'setting_timbatcocpdly': 'charge_overcurrent_protection_delay', 'setting_timbatcocprdly': 'charge_overcurrent_protection_recovery_time', 'setting_curbatdcoc': 'max_discharge_current', 'setting_timbatdcocpdly': 'discharge_overcurrent_protection_delay', 'setting_timbatdcocprdly': 'discharge_overcurrent_protection_recovery_time', 'setting_timbatscprdly': 'short_circuit_protection_recovery_time', 'setting_curbalanmax': 'max_balance_current', 'setting_tmpbatcot': 'charge_overtemperature_protection', 'setting_tmpbatcotpr': 'charge_overtemperature_protection_recovery', 'setting_tmpbatdcot': 'discharge_overtemperature_protection', 'setting_tmpbatdcotpr': 'discharge_overtemperature_protection_recovery', 'setting_tmpbatcut': 'charge_undertemperature_protection', 'setting_tmpbatcutpr': 'charge_undertemperature_protection_recovery', 'setting_tmpmosot': 'mosfet_overtemperature_protection', 'setting_tmpmosotpr': 'mosfet_overtemperature_protection_recovery', 'setting_cellcount': 'cell_count', 'setting_batchargeen': 'setting_charging_enabled', 'setting_batdischargeen': 'setting_discharging_enabled', 'setting_balanen': 'setting_balancer_enabled', 'setting_capbatcell': 'total_battery_capacity', 'setting_scpdelay': 'short_circuit_protection_delay', 'setting_volstartbalan': 'balancing_start_voltage', 'setting_devaddr': 'setting_device_address', 'setting_timprodischarge': 'discharge_precharge_time', 'setting_heaten': 'setting_heating_enabled', 'setting_disable_temp_sensor': 'disable_temperature_sensors', 'setting_lcd_always_on': 'display_always_on', 'setting_smartsleep': 'smart_sleep', 'setting_disablepclmodule': 'disable_pcl_module', 'setting_timedstoreddata': 'timed_stored_data', 'setting_chargingfloatmode': 'charging_float_mode', 'setting_timsmartsleep': 'smart_sleep_delay'}

class MigrationError(RuntimeError):
    pass

def utc():
    return datetime.now(timezone.utc).isoformat()

def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()

def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def create_private(path, data):
    # Never overwrite preflight/rollback evidence; restrict local file mode.
    fd=os.open(path, os.O_CREAT|os.O_EXCL|os.O_WRONLY, 0o600)
    with os.fdopen(fd,'w',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())

def journal(path, event):
    fd=os.open(path, os.O_CREAT|os.O_APPEND|os.O_WRONLY, 0o600)
    with os.fdopen(fd,'a',encoding='utf-8') as f:
        f.write(json.dumps({'at':utc(),**event},ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())

class HAWebSocket:
    """Only official auth, entity_registry/list and entity_registry/update."""
    def __init__(self,url,token):
        from websockets.sync.client import connect
        self.ws=connect(url, open_timeout=15, close_timeout=5, max_size=64*1024*1024, proxy=None)
        self.req_id=0
        try:
            if self.recv().get('type')!='auth_required':raise MigrationError('Unexpected HA auth handshake')
            self.ws.send(json.dumps({'type':'auth','access_token':token}))
            if self.recv().get('type')!='auth_ok':raise MigrationError('HA authorization denied')
        except BaseException:
            self.ws.close();raise
    def recv(self):
        result=json.loads(self.ws.recv(timeout=45))
        if not isinstance(result,dict):raise MigrationError('Unexpected WebSocket result')
        return result
    def call(self,kind,**args):
        if kind not in ('config/entity_registry/list','config/entity_registry/update'):
            raise MigrationError('Unapproved WebSocket method')
        self.req_id+=1;self.ws.send(json.dumps({'id':self.req_id,'type':kind,**args}))
        r=self.recv()
        if r.get('type')!='result' or r.get('id')!=self.req_id:raise MigrationError('Unexpected HA response ID/type')
        if not r.get('success'):
            code=str(r.get('error',{}).get('code','unknown'))
            if not re.fullmatch(r'[A-Za-z0-9_-]{1,60}',code):code='unknown'
            raise MigrationError('HA operation rejected: '+code)
        return r.get('result')
    def list(self):
        result=self.call('config/entity_registry/list')
        if not isinstance(result,list):raise MigrationError('Unexpected entity registry list format')
        return result
    def rename(self,old,new):
        return self.call('config/entity_registry/update',entity_id=old,new_entity_id=new)
    def close(self):self.ws.close()

def exact_targets(bridge,devices,prefix):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,48}',bridge):raise MigrationError('Invalid technical bridge ID')
    if not re.fullmatch(r'[a-z0-9](?:[a-z0-9_]{0,30}[a-z0-9])?',prefix):raise MigrationError('Invalid HA entity prefix')
    if set(devices)!={1,2,3,4} or len(set(devices.values()))!=4:raise MigrationError('Exactly four distinct explicit HA device IDs (1–4) required')
    if not all(re.fullmatch(r'[0-9a-f]{32}',x) for x in devices.values()):raise MigrationError('Provide actual 32-hex HA device registry IDs')
    slug=bridge.lower().replace('-','_')
    return {f'jkbms_{bridge}_bms_{addr}_{field}':{'unique_id':f'jkbms_{bridge}_bms_{addr}_{field}',
        'device_id':devices[addr],'old':f'{domain}.jkbms_{slug}_bms_{addr}_{field}',
        'new':f'{domain}.{prefix}_bms_{addr}_{ENGLISH_NAMES.get(field,field)}',
        'prior_short':f'{domain}.{prefix}_bms_{addr}_{field}'} for addr in range(1,5) for field,domain in CONTRACT}

def preflight(rows,bridge,devices,prefix,reserved=(),manifest_entries=None):
    targets=exact_targets(bridge,devices,prefix)
    registry={};matches={};unexpected=[];errors=[]
    for e in rows:
        eid=e.get('entity_id') if isinstance(e,dict) else None
        if not isinstance(eid,str) or eid in registry:raise MigrationError('Malformed or duplicate registry entry')
        registry[eid]=e;uid=e.get('unique_id');dev=e.get('device_id')
        if e.get('platform')=='mqtt' and uid in targets:matches.setdefault(uid,[]).append(e)
        elif e.get('platform')=='mqtt' and isinstance(uid,str) and uid.startswith(f'jkbms_{bridge}_bms_') and dev in devices.values():unexpected.append(uid)
    if unexpected:errors.append(f'{len(unexpected)} unexpected device MQTT fields; exact scope changed')
    entries=[];pending=[];already=[];reserved=set(reserved)
    for uid,c in sorted(targets.items()):
        es=matches.get(uid,[])
        if len(es)!=1:errors.append(uid+': missing or duplicate unique ID');continue
        e=es[0];rid=e.get('id');old=c['old'];new=c['new']
        if e.get('device_id')!=c['device_id'] or not isinstance(rid,str) or not re.fullmatch(r'[0-9a-f]{32}',rid):errors.append(uid+': device/internal entity ID mismatch');continue
        actual=e['entity_id']
        # Freeze the original exact source in the manifest even after a pilot rename.
        saved_source=next((x['old'] for x in manifest_entries or [] if x['unique_id']==uid),None)
        if saved_source is not None and saved_source not in (old,c['prior_short']):
            errors.append(uid+': saved source is outside the exact legacy naming contract');continue
        source=saved_source or (actual if actual in (old,c['prior_short']) else old)
        entry={k:v for k,v in c.items() if k!='prior_short'}
        entry.update(old=source,registry_id=rid);entries.append(entry)
        old=source
        if actual==new:already.append(entry);continue
        if actual!=old:errors.append(uid+': current entity ID differs from exact source or target');continue
        if new in registry or new in reserved:errors.append(uid+': destination registry/reserved ID occupied');continue
        pending.append(entry)
    if len(entries)!=808:errors.append(f'Only {len(entries)} of expected 808 registry identities matched')
    if len({e['new'] for e in entries})!=len(entries):errors.append('Duplicate target ID')
    if len({e['registry_id'] for e in entries})!=len(entries):errors.append('Duplicate stable registry identity')
    if manifest_entries is not None and entries!=manifest_entries:errors.append('Current registry identity set differs from saved manifest; stop')
    return entries,pending,already,errors,registry

def execute(api,args,devices,reserved,sleep=time.sleep):
    path=Path(args.manifest)
    body={'schema':1,'version':VERSION,'bridge_id':args.bridge_id,'entity_prefix':args.prefix,'devices':{str(k):v for k,v in sorted(devices.items())}}
    saved=None
    if path.exists():
        saved=load_json(path);saved_body=saved.get('body')
        if not isinstance(saved_body,dict) or saved.get('sha256')!=digest(saved_body):raise MigrationError('Saved manifest integrity failed')
        if any(saved_body.get(k)!=v for k,v in body.items()):raise MigrationError('Saved manifest scope differs')
    elif args.apply:raise MigrationError('Run read-only preflight to create manifest first')
    if args.apply and not args.ack_backup_recorder_reviewed:
        raise MigrationError('--apply requires explicit backup/Recorder/references review acknowledgement')
    rows=api.list()
    entries,pending,already,errors,registry=preflight(rows,args.bridge_id,devices,args.prefix,reserved,saved['body']['entries'] if saved else None)
    if errors:
        print(json.dumps({'status':'blocked','expected':808,'matched':len(entries),'blockers':errors},ensure_ascii=False));return 2
    if saved is None:
        body['entries']=entries
        create_private(path,{'body':body,'sha256':digest(body),'created_at':utc(),
            'note':'Private rename-only manifest; inverse maps new back to old. Recorder/history destinations must be separately reviewed. No credentials or raw state.'})
    if not args.apply:
        print(json.dumps({'status':'dry_run_no_changes','expected':808,'pending':len(pending),'already_correct':len(already),'manifest':str(path)}));return 0
    log=path.with_name(path.name+'.journal.local.jsonl')
    limit=min(args.limit or len(pending),len(pending));done=0
    for item in pending[:limit]:
        old,new,uid=item['old'],item['new'],item['unique_id']
        # Latest list is re-read after every successful update and used as next
        # precondition. HA itself rejects a racing target collision.
        current=registry.get(old)
        if not current or current.get('unique_id')!=uid or current.get('device_id')!=item['device_id'] or current.get('id')!=item['registry_id'] or current.get('platform')!='mqtt' or new in registry or new in reserved:
            raise MigrationError('Registry changed before update; stop')
        journal(log,{'status':'attempt','unique_id':uid,'from':old,'to':new})
        try:
            api.rename(old,new)
            rows=api.list();registry={e['entity_id']:e for e in rows}
            current=registry.get(new)
            if not current or old in registry or current.get('unique_id')!=uid or current.get('device_id')!=item['device_id'] or current.get('id')!=item['registry_id'] or current.get('platform')!='mqtt':
                raise MigrationError('Rename readback failed; stop and dry-run again')
        except BaseException as exc:
            journal(log,{'status':'failed_or_uncertain','unique_id':uid,'from':old,'to':new,'error_type':type(exc).__name__});raise
        journal(log,{'status':'confirmed','unique_id':uid,'from':old,'to':new})
        done+=1
        if done%25==0:print(f'Confirmed {done}/{limit}',flush=True)
        sleep(args.delay)
    before=saved['body']['entries'] if saved else entries
    _,remain,correct,errors,_=preflight(list(registry.values()),args.bridge_id,devices,args.prefix,reserved,before)
    if errors:raise MigrationError('Final registry preflight failed; stop and inspect manifest')
    print(json.dumps({'status':'complete' if not remain else 'partial_verified','changed':done,'pending':len(remain),'already_correct':len(correct),'manifest':str(path)}))
    return 0

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--url',default=SUPERVISOR_WS,help='Exact supervisor proxy, or explicitly authorized wss://HA_HOST/api/websocket')
    p.add_argument('--bridge-id',required=True);p.add_argument('--device',required=True,nargs=4,metavar='ADDR=HA_DEVICE_ID')
    p.add_argument('--prefix',default='jkbms');p.add_argument('--manifest',required=True,type=Path)
    p.add_argument('--reserved-ids',type=Path,help='Optional JSON list of additional occupied state/Recorder IDs from read-only preflight')
    p.add_argument('--apply',action='store_true',help='Explicitly apply existing manifest; default read-only')
    p.add_argument('--ack-backup-recorder-reviewed',action='store_true',help='Operator confirms backup, Recorder history destinations and consumers reviewed')
    p.add_argument('--limit',type=int,help='Optional pilot/batch number, default all');p.add_argument('--delay',type=float,default=0.15)
    args=p.parse_args();api=None
    try:
        if args.limit is not None and args.limit<1:raise MigrationError('Limit must be positive')
        if args.delay<0.15 or args.delay>10:raise MigrationError('Delay must be 0.15–10 seconds')
        pairs=[x.split('=',1) for x in args.device];devices={int(a):d for a,d in pairs}
        exact_targets(args.bridge_id,devices,args.prefix)
        reserved=load_json(args.reserved_ids) if args.reserved_ids else []
        if not isinstance(reserved,list) or not all(isinstance(s,str) for s in reserved):raise MigrationError('Reserved IDs must be JSON string list')
        if args.url==SUPERVISOR_WS:token=os.environ.get('SUPERVISOR_TOKEN')
        else:
            u=urlparse(args.url)
            if u.scheme!='wss' or not u.hostname or u.username or u.password or u.path!='/api/websocket' or u.query or u.fragment:raise MigrationError('Use authorized TLS HA WebSocket URL or exact Supervisor proxy')
            token=os.environ.get('HA_ACCESS_TOKEN')
        if not token:raise MigrationError('Authorized token environment is unavailable; cannot proceed')
        api=HAWebSocket(args.url,token);del token
        return execute(api,args,devices,reserved)
    except (MigrationError,ValueError,KeyError,TypeError) as e:
        print('STOP: '+str(e),file=sys.stderr);return 2
    except BaseException as e:
        # Do not echo arbitrary transport errors or connection objects containing credentials.
        print('STOP: '+type(e).__name__+'; inspect private journal and rerun dry-run',file=sys.stderr);return 2
    finally:
        if api:
            try:api.close()
            except Exception:pass
if __name__=='__main__':raise SystemExit(main())
