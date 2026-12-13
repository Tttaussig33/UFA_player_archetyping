"""Regression checks for cohort membership, returning players, and inference."""
import unittest
import numpy as np
import pandas as pd
from followup_data import compare_three, change_group, extend_rows
from followup_stats import holm, cluster_rates, fit_cluster_ols


class FollowupChecks(unittest.TestCase):
    def test_original_players_can_return_after_complete_change(self):
        a=list(range(7)); b=list(range(7,14)); c=a[::-1]
        r=compare_three(a,b,c)
        self.assertEqual(r['changes_from_original'],0)
        self.assertEqual(r['changes_from_previous'],7)
        self.assertEqual(r['original_returning_count'],7)
        self.assertIsNone(compare_three(a,None,c))

    def test_returning_excludes_players_who_never_sat(self):
        r=compare_three(list(range(7)),[0,1,2,7,8,9,10],[0,1,3,4,7,8,11])
        self.assertEqual(r['original_returning_players'],[3,4])
        self.assertEqual(r['changes_from_original'],3)
        self.assertEqual(r['changes_from_previous'],3)

    def test_group_boundaries(self):
        self.assertEqual([change_group(x) for x in [0,1,3,4,6,7,None]],
                         ['0','1-3','1-3','4-6','4-6','7','Unknown'])

    def test_linked_cohort_cannot_reenter_a_run(self):
        # The first broken point has a timeout. Later rolling pairs become
        # eligible, but the linked run stays excluded until a hold resets it.
        stages=[0,1,2,3,0,1]; outcomes=[1,1,1,0,1,0]
        points=[]; rows=[]
        for i,(k,outcome) in enumerate(zip(stages,outcomes)):
            p={'point_id':str(i),'qgoals':i,'receiver':'home','puller':'away',
               'home_possessions':1,'away_possessions':1,'break':outcome,
               'home':{'start_line':list(range(7))},'timeout':i==0,
               'between_timeout':False,'injury':False}
            points.append(p)
            rows.append({'game':'g','quarter':1,'season':2026,'point_id':str(i),
                         'previous_point_id':str(i-1) if i else None,
                         'prior_breaks':k,'no_timeout_pair':i not in [0,1],
                         'current_timeout':i==0,'o_substitutions':0,'break':outcome,
                         'prior_total_throws':8,'prior_possessions':2})
        z=extend_rows(pd.DataFrame(rows),points)
        self.assertEqual(z.linked_no_timeout.tolist(),[False,False,False,False,True,True])
        self.assertEqual(z.history_no_timeout.tolist(),[False,False,False,False,False,True])
        self.assertFalse(z.loc[2,'sat_full_point_eligible'])

    def test_holm_handles_order_and_monotonicity(self):
        np.testing.assert_allclose(holm([.04,.001,.03]),[.06,.003,.06])

    def test_cluster_mean_matches_sample_mean_standard_error(self):
        # One observation per cluster reduces to the ordinary standard error.
        y=np.array([0,1,0,1,1,0,0,1,1,1],float)
        f=pd.DataFrame({'game':range(len(y)),'prior_breaks':0,'break':y})
        r=cluster_rates(f,levels=[0],draws=100)
        self.assertAlmostEqual(r['rows'][0]['se'],y.std(ddof=1)/np.sqrt(len(y)))
        b,c,_=fit_cluster_ols(np.ones((len(y),1)),y,f.game)
        self.assertAlmostEqual(b[0],y.mean())
        self.assertAlmostEqual(c[0,0],y.var(ddof=1)/len(y))

    def test_cluster_ols_matches_hand_calculated_sandwich(self):
        X=np.array([[1,0],[1,1],[1,2],[1,0],[1,2],[1,4]],float)
        y=np.array([0,1,1,0,0,1],float); g=np.array([0,0,1,1,2,2])
        inv=np.linalg.inv(X.T@X); expected=inv@X.T@y
        u=y-X@expected
        scores=[X[g==i].T@u[g==i] for i in range(3)]
        cov=inv@sum(np.outer(s,s) for s in scores)@inv*3/2*5/4
        b,c,_=fit_cluster_ols(X,y,g)
        np.testing.assert_allclose(b,expected,atol=1e-12)
        np.testing.assert_allclose(c,cov,atol=1e-12)


if __name__=='__main__':
    unittest.main()
