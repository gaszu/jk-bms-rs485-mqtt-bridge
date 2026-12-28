"""Offline-only HA MQTT entity rename plan; never contacts HA or applies changes."""
import argparse
import json
from pathlib import Path
import re
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
PREFIX_RE=r'[a-z0-9](?:[a-z0-9_]{0,30}[a-z0-9])?'

def firmware_contract():
    """Read exact stable field keys/domains from the component metadata."""
    h=(ROOT/'components/gaszu_rs485_reader/field_contract.h').read_text()
    fields={}
    for i,typ,key in re.findall(r'case\s+(\d+):return\s+(sensor|binary)\("([^"]+)"',h):
        fields[int(i)]=(key.lower(),'binary_sensor' if typ=='binary' else 'sensor')
    for i,key in re.findall(r'case\s+(\d+):return\s+Field\{"([^"]+)"',h):
        num=int(i);fields[num]=(('diag_' if num>=63 else '')+key.lower(),'sensor')
    for i in range(16):fields[3+i]=(f'cell_{i+1}_volt','sensor');fields[43+i]=(f'cell_{i+1}_ohm','sensor')
    assert set(fields)==set(range(66)), 'Original 66-field contract changed'
    result=list(fields.values())
    extra=(ROOT/'components/gaszu_rs485_reader/extra_fields.h').read_text()
    for group in ('data','setup'):
        body=extra.split(f'inline constexpr ExtraField {group}_fields[]={{',1)[1].split('};',1)[0]
        for line in body.splitlines():
            if not line.startswith('{'):continue
            row=json.loads('['+line[1:-2]+']')
            result.append((('setting_' if group=='setup' else 'data_')+row[0],'binary_sensor' if row[8] else 'sensor'))
    result += [('setting_diag_'+x,'sensor') for x in ('reason','last_setup_at','last_setup_age')]
    assert len(result)==202 and len(set(result))==202, '202-field contract changed'
    return sorted(result)

def english_names():
    text=(ROOT/'components/gaszu_rs485_reader/entity_presentation.h').read_text()
    return dict(re.findall(r'\{"([^"]+)","([^"]+)","[^"]+"\}',text))

def unwrap(data):
    if isinstance(data,list):return data
    for k in ('result','entities'):
        if isinstance(data,dict) and isinstance(data.get(k),list):return data[k]
    raise ValueError('Expected list or WebSocket result containing entity registry entries')

def make_plan(entries,bridge_id,addresses,prefix='jkbms',reserved=()):
    if not re.fullmatch(PREFIX_RE,prefix):raise ValueError('Invalid HA entity prefix')
    if not addresses or any(not 1<=n<=15 for n in addresses) or len(set(addresses))!=len(addresses):raise ValueError('Addresses must be distinct 1–15')
    names=english_names()
    expected={f'jkbms_{bridge_id}_bms_{a}_{suffix}':(f'{domain}.{prefix}_bms_{a}_{names.get(suffix,suffix)}',domain) for a in addresses for suffix,domain in firmware_contract()}
    registry={x['entity_id']:x for x in entries if isinstance(x,dict) and isinstance(x.get('entity_id'),str)}
    if len(registry)!=sum(isinstance(x,dict) and isinstance(x.get('entity_id'),str) for x in entries):raise ValueError('Duplicate entity_id in registry input')
    candidates={}
    for e in registry.values():
        if e.get('platform')!='mqtt':continue
        uid=e.get('unique_id')
        if uid in expected:candidates.setdefault(uid,[]).append(e)
    changes=[];already=[];blockers=[];reserved=set(reserved)
    for uid,(target,domain) in expected.items():
        matches=candidates.get(uid,[])
        if len(matches)!=1:
            blockers.append({'unique_id':uid,'reason':'missing_or_duplicate_registry_match','count':len(matches)});continue
        e=matches[0];old=e['entity_id']
        if old.split('.',1)[0]!=domain:
            blockers.append({'unique_id':uid,'reason':'unexpected_domain','old':old,'target':target});continue
        if old==target:already.append(old);continue
        if target in registry or target in reserved:
            blockers.append({'unique_id':uid,'reason':'target_reserved_or_collision','old':old,'target':target});continue
        changes.append({'entity_id':old,'new_entity_id':target,'unique_id':uid})
    if len({x['new_entity_id'] for x in changes})!=len(changes):raise AssertionError('duplicate targets')
    return {'status':'blocked' if blockers else 'preflight_registry_only',
            'note':'Offline plan, not applied. Separately check HA states and Recorder history/statistics destination metadata, back up and obtain approval before any changes.',
            'expected':len(expected),'already_correct':already,'changes':changes,'blockers':blockers,
            'reverse_plan':[{'entity_id':c['new_entity_id'],'new_entity_id':c['entity_id'],'unique_id':c['unique_id']} for c in reversed(changes)]}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('registry_json',type=Path);p.add_argument('--bridge-id',required=True);p.add_argument('--addresses',type=int,nargs='+',required=True);p.add_argument('--prefix',default='jkbms');p.add_argument('--reserved-ids',type=Path,help='Optional JSON list of additional occupied state/Recorder metadata IDs (read-only export)');a=p.parse_args()
    reserved=json.loads(a.reserved_ids.read_text()) if a.reserved_ids else []
    if not isinstance(reserved,list) or not all(isinstance(x,str) for x in reserved):raise ValueError('reserved-ids must be a JSON string list')
    print(json.dumps(make_plan(unwrap(json.loads(a.registry_json.read_text())),a.bridge_id,a.addresses,a.prefix,reserved),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
