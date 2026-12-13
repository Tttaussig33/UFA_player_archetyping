"""Checks for run-stage denominators and substitution measurement."""
import unittest
import pandas as pd
from describe_decisions import run_stages, substitutions, valid_duration, role


class DecisionChecks(unittest.TestCase):
    def points(self, outcomes):
        return [{"game":"g","quarter":1,"qgoals":i,"point_id":str(i),"outcome":"goal","break":x} for i,x in enumerate(outcomes)]

    def pairs(self, edges):
        return pd.DataFrame([{"previous_point_id":str(a),"point_id":str(b)} for a,b in edges])

    def test_each_transition_is_a_distinct_stage(self):
        p = self.points([0,1,1,1,1,0,1])
        k = run_stages(p,self.pairs(zip(range(6),range(1,7))))
        self.assertEqual(list(k.values()),[0,0,1,2,3,4,0])

    def test_gap_does_not_create_a_first_break(self):
        p = self.points([1,1,1,0,1,1])
        k = run_stages(p,self.pairs([(0,1),(2,3),(3,4),(4,5)]))
        self.assertEqual(list(k.values()),[0,1,None,None,0,1])

    def test_timeout_exclusion_does_not_join_nonadjacent_points(self):
        p = self.points([1,1,1,0])
        p[1]["timeout"] = True
        k = run_stages(p,self.pairs([(0,1),(1,2),(2,3)]))
        # Eligibility is filtered later; the third point still follows TWO breaks.
        self.assertEqual(k["2"],2)

    def test_quarter_opener_resets(self):
        p = self.points([1,1]); p[1].update(quarter=2,qgoals=0)
        k = run_stages(p,pd.DataFrame(columns=["point_id","previous_point_id"]))
        self.assertEqual(list(k.values()),[0,0])

    def test_identity_overlap_not_list_order(self):
        line=list("abcdefg")
        self.assertEqual(substitutions(line,line[::-1]),0)
        self.assertEqual(substitutions(line,list("abcdefx")),1)
        self.assertEqual(substitutions(line,list("hijklmn")),7)
        self.assertIsNone(substitutions(None,line))

    def test_clock_requires_two_stream_agreement(self):
        prev={"elapsed":30,"elapsed_away":31}
        self.assertEqual(valid_duration(prev,{"elapsed":80,"elapsed_away":81}),50)
        self.assertIsNone(valid_duration(prev,{"elapsed":80,"elapsed_away":80}))
        self.assertIsNone(valid_duration(prev,{"elapsed":20,"elapsed_away":21}))

    def test_role_does_not_classify_sparse_history(self):
        self.assertEqual(role(0,19),"unknown")
        self.assertEqual(role(6,20),"defense")
        self.assertEqual(role(14,20),"offense")
        self.assertEqual(role(10,20),"mixed")


if __name__ == "__main__":
    unittest.main()
