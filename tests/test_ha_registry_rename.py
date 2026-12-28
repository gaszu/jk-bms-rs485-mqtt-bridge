"""Purely offline fake registry; no HTTP/WebSocket or token access."""
import contextlib,io,json,sys,tempfile,types,unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from plan_entity_ids import firmware_contract,english_names
from ha_registry_rename import ENGLISH_NAMES,CONTRACT,MigrationError,execute,exact_targets,load_json,HAWebSocket
BRIDGE='gaszu-esp32-bench'
DEVICES={a:f'{a:032x}' for a in range(1,5)}
def fixture():
    return [{'entity_id':v['old'],'unique_id':uid,'platform':'mqtt','device_id':v['device_id'],'id':f'{i+100:032x}'} for i,(uid,v) in enumerate(exact_targets(BRIDGE,DEVICES,'jkbms').items())]
class FakeHA:
    def __init__(self):self.rows=fixture();self.calls=[];self.fail_after_update=False
    def list(self):self.calls.append('list');return [dict(x) for x in self.rows]
    def rename(self,old,new):
        self.calls.append((old,new));matches=[e for e in self.rows if e['entity_id']==old]
        assert len(matches)==1 and not any(e['entity_id']==new for e in self.rows)
        matches[0]['entity_id']=new
        if self.fail_after_update:raise TimeoutError('synthetic timeout after server changed registry')
class Rename(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'manifest.local.json';self.api=FakeHA()
    def tearDown(self):self.tmp.cleanup()
    def args(self,apply=False,limit=None,ack=True):return types.SimpleNamespace(manifest=self.path,bridge_id=BRIDGE,prefix='jkbms',apply=apply,limit=limit,ack_backup_recorder_reviewed=ack,delay=.15)
    def run_plan(self,apply=False,limit=None,ack=True,reserved=()):
        with contextlib.redirect_stdout(io.StringIO()):return execute(self.api,self.args(apply,limit,ack),DEVICES,reserved,sleep=lambda _:None)
    def test_exact_firmware_contract_and_dry_run(self):
        self.assertEqual(CONTRACT,firmware_contract());self.assertEqual(ENGLISH_NAMES,english_names());self.assertEqual(self.run_plan(),0);self.assertEqual(self.api.calls,['list'])
        self.assertEqual(len(load_json(self.path)['body']['entries']),808);self.assertEqual(self.path.stat().st_mode&0o777,0o600)
    def test_pilot_and_resume(self):
        self.assertEqual(self.run_plan(),0);self.assertEqual(self.run_plan(True,1),0);self.assertEqual(self.run_plan(True,2),0)
        updates=[x for x in self.api.calls if isinstance(x,tuple)];self.assertEqual(len(updates),3);self.assertEqual(len(set(updates)),3)
        self.assertEqual(self.run_plan(True),0);self.assertEqual(sum(isinstance(x,tuple) for x in self.api.calls),808)
        self.assertEqual(self.run_plan(True),0);self.assertEqual(sum(isinstance(x,tuple) for x in self.api.calls),808)
    def test_collision_and_wrong_device(self):
        self.api.rows.append({'entity_id':'binary_sensor.jkbms_bms_1_balancing','unique_id':'other','platform':'mqtt','id':'f'*32,'device_id':'e'*32})
        self.assertEqual(self.run_plan(),2);self.assertFalse(self.path.exists());self.assertEqual(self.api.calls,['list'])
        self.api=FakeHA();self.api.rows[0]['device_id']=DEVICES[2];self.assertEqual(self.run_plan(),2);self.assertFalse(self.path.exists())
    def test_uncertain_update_no_repeat(self):
        self.assertEqual(self.run_plan(),0);self.api.fail_after_update=True
        with self.assertRaises(TimeoutError):self.run_plan(True,10)
        self.assertEqual(sum(isinstance(x,tuple) for x in self.api.calls),1)
        self.api.fail_after_update=False;self.assertEqual(self.run_plan(),0);self.assertEqual(self.run_plan(True,1),0)
        updates=[x for x in self.api.calls if isinstance(x,tuple)];self.assertEqual(len(updates),2);self.assertNotEqual(updates[0],updates[1])
    def test_requires_ack_manifest_integrity_and_exact_prefix(self):
        with self.assertRaises(MigrationError):self.run_plan(True,1)
        self.assertEqual(self.run_plan(),0)
        with self.assertRaises(MigrationError):self.run_plan(True,1,ack=False)
        doc=load_json(self.path);doc['body']['entries'][0]['new']='sensor.unrelated';self.path.write_text(json.dumps(doc))
        with self.assertRaises(MigrationError):self.run_plan(True,1)
        self.api=FakeHA();self.path.unlink();self.api.rows[0]['entity_id']='sensor.manually_renamed';self.assertEqual(self.run_plan(),2)
    def test_prior_short_names(self):
        for row in self.api.rows:
            row['entity_id']=row['entity_id'].replace('jkbms_gaszu_esp32_bench_bms_','jkbms_bms_')
        self.assertEqual(self.run_plan(),0)
        plan=load_json(self.path)['body']['entries']
        self.assertTrue(any(x['old']=='sensor.jkbms_bms_1_cell_1_volt' and x['new']=='sensor.jkbms_bms_1_cell_voltage_1' for x in plan))
        self.assertEqual(self.run_plan(True,1),0)
        self.assertEqual(self.run_plan(True),0)
        self.assertEqual(self.run_plan(),0)
    def test_protocol_exact(self):
        class Socket:
            def __init__(self):self.ready=[{'type':'auth_required'},{'type':'auth_ok'},{'type':'result','id':1,'success':True,'result':[]}];self.out=[]
            def recv(self,timeout):return json.dumps(self.ready.pop(0))
            def send(self,message):self.out.append(json.loads(message))
            def close(self):pass
        socket=Socket()
        # Fake the library module, test protocol only; no socket created.
        ws=types.ModuleType('websockets');sync=types.ModuleType('websockets.sync');client=types.ModuleType('websockets.sync.client');client.connect=lambda *a,**k:socket
        with patch.dict(sys.modules,{'websockets':ws,'websockets.sync':sync,'websockets.sync.client':client}):
            api=HAWebSocket('ws://supervisor/core/websocket','synthetic-test-token');self.assertEqual(api.list(),[])
            with self.assertRaises(MigrationError):api.call('config/entity_registry/remove')
            self.assertEqual(socket.out,[{'type':'auth','access_token':'synthetic-test-token'},{'id':1,'type':'config/entity_registry/list'}]);api.close()
if __name__=='__main__':unittest.main()
