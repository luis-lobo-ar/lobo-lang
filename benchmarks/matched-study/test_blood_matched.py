import unittest
import blood_matched as S

class BloodMatchedTests(unittest.TestCase):
 def test_balanced_schedule(self):
  rows=S.schedule();self.assertEqual(len(rows),36)
  self.assertEqual(len({(r['family'],r['phase'],r['language']) for r in rows}),36)
  self.assertEqual({r['reasoning'] for r in rows},{'high'})
 def test_prompt_once_and_no_answer_leak(self):
  for lang in S.LANGUAGES:
   row=dict(family='ledger',phase='comprehension',language=lang)
   prompt=S.comprehension_prompt(row)
   self.assertEqual(prompt.count('Task family:'),1)
   self.assertNotIn('FILE check.py',prompt);self.assertNotIn('FILE app.',prompt)
   self.assertIn('Closed input domain',prompt)
 def test_strict_response_shape(self):
  a=S.B.correct_comprehension('frames')
  self.assertTrue(S.grade_comprehension('frames',a)['accepted'])
  self.assertFalse(S.grade_comprehension('frames',a|{'explanation':'extra'})['accepted'])
  self.assertFalse(S.grade_comprehension('frames',None)['accepted'])
 def test_blood_frame_normalization(self):
  self.assertEqual(S.normalize_blood('frames',{'frames':[[0,1,255],[]],'consumed':5,'error':0}),{'frames':['0001ff',''],'consumed':5,'error':0})
  with self.assertRaises(ValueError):S.normalize_blood('frames',{'frames':[[True]],'consumed':3,'error':0})
 def test_construction_is_not_reference(self):
  for f in S.B.FAMILIES:
   files=S.fixtures(dict(family=f,phase='construction',language='blood'))
   self.assertNotEqual(files['logic.blood'],S.C.reference(f))
 def test_old_input_objects_not_mutated(self):
  self.assertEqual(S.B.MODEL,'gpt-5.6-luna')
  self.assertEqual(S.B.DEADLINE,120);self.assertEqual(S.B.TOOL_LIMIT,16);self.assertEqual(S.B.CHECK_LIMIT,6)

 def test_actual_trial_prompt_matches_registered_prompt(self):
  import tempfile
  from pathlib import Path
  from unittest.mock import patch
  S.configure()
  row=dict(index=0,family='scheduler',phase='comprehension',language='blood')
  with tempfile.TemporaryDirectory() as tmp:
   with patch.object(S.B.subprocess,'Popen',side_effect=FileNotFoundError('deliberate mock; no model call')):
    result=S.trial_function()(row,Path(tmp))
   self.assertEqual((Path(tmp)/'trial-00/prompt.txt').read_text(),S.comprehension_prompt(row))
   self.assertEqual(result['status'],'infrastructure_error')
   S.shutil.rmtree(result['workspace'])
 def test_fixed_and_identity_protection(self):
  import tempfile
  from pathlib import Path
  row=dict(family='ledger',phase='construction',language='lobo');files=S.fixtures(row)
  with tempfile.TemporaryDirectory() as tmp:
   folder=Path(tmp);S.B.save_sources(folder,files)
   (folder/'scratch').mkdir();(folder/'scratch/probe.txt').write_text('disposable')
   self.assertEqual(S.integrity(folder,files,'lobo'),[])
   (folder/'model.lobo').write_text('changed')
   self.assertIn('modified:model.lobo',S.integrity(folder,files,'lobo'))
 def test_answers_are_strict_json_types(self):
  answer=S.B.correct_comprehension('ledger')
  answer['predictions'][0]['balance']=True
  self.assertFalse(S.grade_comprehension('ledger',answer)['accepted'])
 def test_base_closed_domain_excludes_new_fields(self):
  self.assertFalse(S.B.valid_input('scheduler',{'budget':0,'jobs':[{'id':0,'cost':0,'deps':[],'priority':1}]}))
  self.assertFalse(S.B.valid_input('ledger',{'initial':0,'events':[[4,0]]}))

if __name__=='__main__':unittest.main()

