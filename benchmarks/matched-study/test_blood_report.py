import unittest
import blood_report as R
class ReportTests(unittest.TestCase):
 def row(self,family,language,usage,accepted,status='completed'):
  return dict(assignment=dict(family=family,phase='construction',language=language),usage=usage,accepted=accepted,status=status,agent_wall_s=90,grading=dict(accepted=True,passed=94,total=94,cases=[]))
 def test_unknowns_never_become_zero(self):
  rows=[self.row('a','lobo',None,False,'wall_limit')]
  self.assertIsNone(R.account(rows)['reported_tokens']);self.assertEqual(R.account(rows)['unknown'],1)
 def test_failed_usage_included_and_timeout_candidate_separate(self):
  rows=[self.row('a','blood',dict(input_tokens=20,output_tokens=3),False,'wall_limit'),self.row('b','blood',dict(input_tokens=10,output_tokens=2),True)]
  g=R.aggregate(rows);self.assertEqual(g['reported_tokens'],35);self.assertEqual(g['timely_accepted'],1);self.assertEqual(g['candidate_correct'],2)
 def test_pairs_match_family_and_phase(self):
  rows=[self.row('a','lobo',dict(input_tokens=10,output_tokens=0),True),self.row('a','blood',dict(input_tokens=20,output_tokens=0),True),self.row('b','lobo',None,False),self.row('b','blood',dict(input_tokens=30,output_tokens=0),True)]
  p=R.contrast(rows,'blood');self.assertEqual(p['matched_pairs'],2);self.assertEqual(p['complete_token_pairs'],1);self.assertEqual(p['median_token_ratio'],2)
