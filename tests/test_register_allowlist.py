"""Read-only factual catalog to firmware allowlist consistency (no network)."""
import json, re, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ROWS=json.loads((ROOT/'docs/register-catalog/catalog.json').read_text())['fields']
HEADER=(ROOT/'components/gaszu_rs485_reader/extra_fields.h').read_text()
def descriptors(group):
    body=HEADER.split(f'inline constexpr ExtraField {group}_fields[]={{',1)[1].split('};',1)[0]
    return [json.loads('['+line[1:-2]+']') for line in body.splitlines() if line.startswith('{')]
D={'setup':descriptors('setup'),'data':descriptors('data')}
class RegisterAllowlist(unittest.TestCase):
    def test_setup_exact_63(self):
        wanted={}
        for row in ROWS:
            if row['profile']!='V1.1' or row['base']!='0x1000' or not row['readable']:continue
            if row['cell_index'] is not None and row['cell_index']>=16:continue
            if row['field']=='Data-field enable control 0':continue
            key=re.sub(r'[^a-zA-Z0-9]+','_',row['field']).strip('_').lower().replace('volsoc100','volsoc100_pct').replace('volsoc0','volsoc0_pct')
            wanted[key]=row
        self.assertEqual(len(wanted),63)
        self.assertEqual({f[0] for f in D['setup']},set(wanted))
        for key,label,unit,off,width,sign,decimals,bit,binary,boolean,mask in D['setup']:
            row=wanted[key]
            self.assertEqual(off,int(row['offset'],16)+6+(row['byte_index'] or 0))
            self.assertEqual(width,row['field_bytes']);self.assertEqual(bit,row['bit'] if row['bit'] is not None else -1)
            self.assertEqual(sign,row['declared_type'].startswith('INT'))
            self.assertEqual(decimals,{0.001:3,0.1:1,0.01:2}.get(row['scale'],0))
            self.assertEqual(unit,'' if row['unit'] in (None,'count') else row['unit'])
    def test_data_documented_70(self):
        rows=[r for r in ROWS if r['profile']=='V1.1' and r['base']=='0x1200' and r['readable']]
        self.assertEqual(len(D['data']),70)
        for key,label,unit,off,width,sign,decimals,bit,binary,boolean,mask in D['data']:
            matches=[r for r in rows if int(r['offset'],16)+6+(r['byte_index'] or 0)==off and r['field_bytes']==width and (bit<0 or r['bit']==bit)]
            self.assertTrue(matches,key)
            # Raw bitmask is not a guessed bit; at least one named bit exists.
            if mask and bit<0:self.assertTrue(any(r['bit'] is not None or r['field'] in ('UserAlarm','UserAlarm2') for r in matches),key)
            if bit>=0:self.assertTrue(any(r['bit']==bit for r in matches),key)
            if not mask and bit<0:
                self.assertTrue(any(r['declared_type'].startswith('INT')==sign for r in matches),key)
    def test_bounds_and_no_write(self):
        for group,rows in D.items():
            self.assertEqual(len({f[0] for f in rows}),len(rows))
            for f in rows:self.assertTrue(6<=f[3] and f[3]+f[4]<=299,(group,f))
        self.assertTrue(all(not r['write_enabled'] for r in ROWS))
if __name__=='__main__':unittest.main()
