"""Synthetic migration plan checks; no HA connection or changes."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from plan_entity_ids import firmware_contract,make_plan
class EntityPlan(unittest.TestCase):
 def sample(self):
  return [{'entity_id':f'{domain}.jkbms_gaszu_esp32_bench_bms_{a}_{suffix}','unique_id':f'jkbms_gaszu-esp32-bench_bms_{a}_{suffix}','platform':'mqtt'} for a in range(1,5) for suffix,domain in firmware_contract()]
 def test_entire_contract(self):
  p=make_plan(self.sample(),'gaszu-esp32-bench',[1,2,3,4]);self.assertEqual(p['expected'],808);self.assertEqual(len(p['changes']),808);self.assertEqual(len(p['reverse_plan']),808);self.assertFalse(p['blockers']);self.assertTrue(any(x['new_entity_id']=='binary_sensor.jkbms_bms_1_balance_action' for x in p['changes']))
 def test_collision_and_reserved(self):
  rows=self.sample();rows.append({'entity_id':'binary_sensor.jkbms_bms_1_balance_action','unique_id':'other','platform':'mqtt'})
  p=make_plan(rows,'gaszu-esp32-bench',[1,2,3,4],reserved=['sensor.jkbms_bms_1_cell_1_volt']);self.assertEqual(p['status'],'blocked');self.assertEqual(len(p['blockers']),2)
 def test_missing_and_duplicate(self):
  rows=self.sample();entry=rows.pop();rows.append(dict(rows[0],entity_id='sensor.other_entity'))
  p=make_plan(rows,'gaszu-esp32-bench',[1,2,3,4]);self.assertEqual(p['status'],'blocked');self.assertEqual(len(p['blockers']),2)
 def test_already_renamed(self):
  rows=self.sample();f=rows[0];before=f['entity_id'];f['entity_id']=before.replace('jkbms_gaszu_esp32_bench_bms_','jkbms_bms_');p=make_plan(rows,'gaszu-esp32-bench',[1,2,3,4]);self.assertEqual(len(p['already_correct']),1);self.assertEqual(len(p['changes']),807)
if __name__=='__main__':unittest.main()
