"""Integrity checks, no BMS or network access."""
import csv,json,unittest,re
from pathlib import Path
from collections import defaultdict, Counter
P=Path(__file__).parent
D=json.loads((P/'catalog.json').read_text())
R=D['fields']
class TestCatalog(unittest.TestCase):
 def test_header(self):
  self.assertEqual(len(R),618)
  self.assertEqual(Counter(x['profile'] for x in R),{'V1.1':321,'V1.0':297})
 def test_addresses(self):
  for x in R:
   self.assertEqual(int(x['address'],16),int(x['base'],16)+int(x['offset'],16))
   self.assertEqual(int(x['offset'],16)%2,0)
   self.assertIn(x['access'],('R','RW','W'))
   self.assertEqual(x['readable'],x['access']!='W')
   self.assertFalse(x['write_enabled'])
   self.assertEqual(x['compatibility_HW15_FW15_41'],'unverified')
   self.assertEqual(x['compatibility_HW19'],'unverified')
   self.assertTrue(1<=x['pdf_page']<=D['sources'][x['profile']]['pages'])
 def test_coverage(self):
  for v in ('V1.0','V1.1'):
   for name in ('CellVol','CellWireRes','CellConWireRes'):
    family=[x for x in R if x['profile']==v and re.fullmatch(name+r'\d+',x['field'])]
    self.assertEqual({x['cell_index'] for x in family},set(range(32)))
    self.assertEqual(sum(x['model_16S']=='not physical cell on 16S' for x in family),16)
 def test_profile_differences(self):
  by={(x['profile'],x['base'],x['field']):x for x in R}
  self.assertNotIn(('V1.0','0x1000','VolCellRCV'),by)
  self.assertNotIn(('V1.0','0x1000','VolCellRFV'),by)
  self.assertNotIn(('V1.1','0x1000','TMPBatOTA'),by)
  self.assertEqual(by[('V1.0','0x1000','CellConWireRes15')]['declared_type'],'UINT47')
  self.assertEqual(by[('V1.1','0x1000','CellConWireRes15')]['declared_type'],'UINT32')
  self.assertEqual(by[('V1.1','0x1200','HeatCurrent')]['declared_type'],'INT16')
  self.assertEqual(by[('V1.0','0x1200','HeatCurrent')]['declared_type'],'UINT16')
  self.assertIsNone(by[('V1.1','0x1200','PLCModule anomaly')]['bit'])
 def test_no_overlapping_register_groups(self):
  groups=defaultdict(set)
  for x in R:groups[(x['profile'],x['base'])].add((int(x['offset'],16),x['parent_register_bytes']))
  for k,g in groups.items():
   sorted_g=sorted(g)
   for (o,l),(next_o,_) in zip(sorted_g,sorted_g[1:]):self.assertLessEqual(o+l,next_o,k)
 def test_unique_and_csv(self):
  keys=[(x['profile'],x['base'],x['offset'],x['field'],x['bit'],x['byte_index']) for x in R]
  self.assertEqual(len(keys),len(set(keys)))
  with (P/'catalog.csv').open() as f: self.assertEqual(len(list(csv.DictReader(f))),len(R))
if __name__=='__main__':unittest.main()
