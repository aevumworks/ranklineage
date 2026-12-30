import hashlib,json,subprocess,sys,unittest
from copy import deepcopy
from pathlib import Path
from vitest_attempt_receipt import review
ROOT=Path(__file__).parent;STUDY=ROOT/'studies/vitest-eval-status'

class CapturedAttempts(unittest.TestCase):
 def setUp(self):
  self.plan=json.loads((STUDY/'attempt-strict-plan.json').read_text());self.obs=json.loads((STUDY/'retry-observed.json').read_text())['cases']
 def test_report_collision_and_policy(self):
  self.assertTrue(all(self.obs[0]['report']==self.obs[i]['report'] for i in (1,2,4)))
  self.assertEqual([review(self.plan,x)['matches'] for x in self.obs],[True,False,False,False,False]);self.assertEqual([review(self.plan,x)['attempts_observed'] for x in self.obs],[1,2,3,3,3]);self.assertEqual([review(self.plan,x)['failed_attempts_observed'] for x in self.obs],[0,1,2,3,0])
  self.assertTrue(review({'min_attempts':1,'max_attempts':3,'max_failed_attempts':2},self.obs[2])['matches']);self.assertTrue(review({'min_attempts':3,'max_attempts':3,'max_failed_attempts':0},self.obs[4])['matches'])
 def test_refuse_unavailable_or_inconsistent_trace(self):
  for mutation in ('missing','duplicate','wrong_status'):
   x=deepcopy(self.obs[1]);
   if mutation=='missing':x['trace']=[]
   elif mutation=='duplicate':x['trace'][1]['attempt']=1
   else:x['trace'][-1]['status']='failed'
   with self.assertRaises(ValueError):review(self.plan,x)
 def test_cli_pins_and_exit(self):
  p=STUDY/'attempt-strict-plan.json';o=STUDY/'retry-observed.json';pin=lambda x:hashlib.sha256(x.read_bytes()).hexdigest();args=[sys.executable,'-S','-B',str(ROOT/'vitest_attempt_receipt.py'),str(p),str(o),'--plan-sha256',pin(p),'--observation-sha256',pin(o),'--case']
  for x in self.obs:
   r=subprocess.run(args+[x['case']],capture_output=True);self.assertEqual(r.returncode,0 if x['case']=='stable' else 1);self.assertEqual(json.loads(r.stdout),review(self.plan,x))
  self.assertEqual(subprocess.run(args+['missing'],capture_output=True).returncode,2)
if __name__=='__main__':unittest.main()
