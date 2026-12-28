import unittest
import context_author_report as R
class ReportTests(unittest.TestCase):
 def test_unknown_is_not_zero_or_a_pair(self):
  rows=[dict(assignment=dict(task='x',phase='construction',arm='control'),status='completed',accepted=True,usage={'input_tokens':100,'output_tokens':10},agent_wall_s=1,command_tool_items=2,compiler_requests=1,requests=[],grading=dict(accepted=True,total=3,passed=3,cases=[{}]*3)),dict(assignment=dict(task='x',phase='construction',arm='tools'),status='wall_limit',accepted=False,usage=None,agent_wall_s=120,command_tool_items=3,compiler_requests=1,requests=[],grading=dict(accepted=False,total=3,passed=0))]
  j=R.summarize(rows);self.assertEqual(j['known_usage'],1);self.assertIsNone(j['pairs'][0]['token_ratio_tools_control']);self.assertEqual(j['development']['executed'],3);self.assertEqual(j['development']['planned'],6)
 def test_known_pair_and_exposure(self):
  base=dict(status='completed',accepted=True,usage={'input_tokens':100,'output_tokens':20},agent_wall_s=10,command_tool_items=2,compiler_requests=2,grading=dict(accepted=True,total=9,passed=9),requests=[])
  a=base|dict(assignment=dict(task='x',phase='comprehension',arm='control'))
  b=base|dict(assignment=dict(task='x',phase='comprehension',arm='tools'),usage={'input_tokens':80,'output_tokens':10},requests=[dict(request={'op':'context'},response={'format':'lobo-context/0.1','status':'ok'})])
  j=R.summarize([a,b]);self.assertEqual(j['pairs'][0]['token_ratio_tools_control'],.75);self.assertEqual(j['exposure']['context_attempted'],1);self.assertEqual(j['exposure']['context_ok'],1)
