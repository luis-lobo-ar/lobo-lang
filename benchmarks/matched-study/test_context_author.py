import tempfile,unittest,json
from pathlib import Path
import context_author as S
class ContextAuthorTests(unittest.TestCase):
 def test_balanced_fresh_schedule(self):
  rows=S.schedule();self.assertEqual(len(rows),12)
  for task in S.TASKS:self.assertEqual({r['arm'] for r in rows if r['task']==task},{'control','tools'})
 def test_only_treatment_exposes_new_commands(self):
  self.assertNotIn('"context"',S.tool_help('control'));self.assertIn('"context"',S.tool_help('tools'))
  self.assertIn('"author"',S.tool_help('tools'));self.assertEqual(S.MODEL,'gpt-5.6-luna')
 def test_independent_boundary_oracles(self):
  self.assertEqual(S.oracle('parcel',[10,2,20]),21)
  self.assertEqual(S.oracle('parcel',[10,2,20],True),21)
  self.assertEqual(S.oracle('parcel',[10,2,21],True),27)
  self.assertEqual(S.oracle('reservation',[1,3,1]),0)
  self.assertEqual(S.oracle('reservation',[1,3,1],True),6)
 def test_strict_answer_types_and_keys(self):
  a=S.answer('parcel');self.assertTrue(S.grade_comprehension('parcel',a)['accepted'])
  self.assertFalse(S.grade_comprehension('parcel',a|{'extra':1})['accepted'])
  a['predictions'][0]=True;self.assertFalse(S.grade_comprehension('parcel',a)['accepted'])
 def test_path_boundary(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);(root/'a.lobo').write_text('x');self.assertEqual(S.safe(root,'a.lobo'),root/'a.lobo')
   for p in ['../a.lobo','/etc/passwd']:
    with self.assertRaises(ValueError):S.safe(root,p)
   (root/'alias').symlink_to(root/'a.lobo')
   with self.assertRaises(ValueError):S.safe(root,'alias')
 def test_registrations_are_same_problem_bytes(self):
  for task in S.TASKS:
   a=S.materials(task,'control');b=S.materials(task,'tools')
   for name in ['logic.lobo','logic.lobo.ids.json','policy.lobo','TASK.txt','GUIDE.txt']:
    self.assertEqual(a[name],b[name])
 def test_candidate_selection_rejects_escape(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);(root/'logic.lobo').write_text('x')
   self.assertEqual(S.candidate(root,'{"candidate":"logic.lobo"}'),root/'logic.lobo')
   with self.assertRaises(ValueError):S.candidate(root,'{"candidate":"../logic.lobo"}')
 def test_construction_starts_incomplete(self):
  for task in S.TASKS:
   if task.endswith('construction'):self.assertNotEqual(S.materials(task,'control')['logic.lobo'],S.logic(task.split('-')[0]))

class ToolAvailabilityTests(unittest.TestCase):
 def test_actual_controller_rejects_treatment_ops_for_control(self):
  with tempfile.TemporaryDirectory() as t:
   folder=Path(t);row=dict(arm='control',phase='construction')
   for op in ['context','author']:
    with self.assertRaisesRegex(ValueError,'unavailable'):S.serve(folder,{},row,dict(op=op,file='logic.lobo'),folder/'out')
 def test_comprehension_controller_is_static(self):
  with tempfile.TemporaryDirectory() as t:
   folder=Path(t);row=dict(arm='tools',phase='comprehension')
   for op in ['sync','author']:
    with self.assertRaisesRegex(ValueError,'read-only'):S.serve(folder,{},row,dict(op=op,file='logic.lobo'),folder/'out')
 def test_same_model_and_budgets_declared(self):
  self.assertEqual((S.DEADLINE,S.TOOL_LIMIT,S.CHECK_LIMIT),(120,16,6))
  for task in S.TASKS:
   for arm in ['control','tools']:self.assertIn('SIX shared',S.materials(task,arm)['TOOLS.txt'])

class AcceptanceBoundaryTests(unittest.TestCase):
 def test_timely_correct_candidate_is_required(self):
  self.assertTrue(S.timely_accept('completed',True,16,6,[]))
  for status,correct,commands,requests,issues in [('wall_limit',True,1,1,[]),('completed',False,1,1,[]),('completed',True,17,1,[]),('completed',True,1,7,[]),('completed',True,1,1,['modified'])]:
   self.assertFalse(S.timely_accept(status,correct,commands,requests,issues))
 def test_operation_permissions(self):
  self.assertTrue(S.allowed_operation('tools','construction','author'))
  self.assertTrue(S.allowed_operation('tools','comprehension','context'))
  self.assertFalse(S.allowed_operation('control','construction','context'))
  self.assertFalse(S.allowed_operation('tools','comprehension','author'))
  self.assertFalse(S.allowed_operation('tools','construction','unknown'))


class ContractAnswerTests(unittest.TestCase):
 def test_contract_domains_are_sets_and_booleans_are_not_integers(self):
  a=S.answer('parcel');a['helper_contract']['zones']=[2,1]
  self.assertTrue(S.grade_comprehension('parcel',a)['accepted'])
  a['helper_contract']['zones']=[True,2]
  self.assertFalse(S.grade_comprehension('parcel',a)['accepted'])

if __name__=='__main__':unittest.main()
