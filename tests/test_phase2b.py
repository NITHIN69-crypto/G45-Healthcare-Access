import unittest
import numpy as np
import pandas as pd

from ml_engine.clustering.phase2b_models import barrier_matrices, clara_pam, famd_transform
from ml_engine.clustering.lca_stepmix import fit_lca_grid, lca_subsample_stability


class BarrierRepresentationTests(unittest.TestCase):
    def test_proportion_and_presence_keep_observed_zero_distinct_from_missing(self):
        frame=pd.DataFrame({"eligible_for_barrier_clustering":[True,True,False],
          "barrier_share_service_unavailability":[1.0,0.0,np.nan],
          "barrier_share_quality_or_doctor_unavailability":[0.0,0.0,np.nan],
          "barrier_share_facility_too_far":[0.0,0.0,np.nan],
          "barrier_share_long_wait":[0.0,0.0,np.nan],
          "barrier_share_financial_constraint":[0.0,0.0,np.nan],
          "barrier_reported_service_unavailability":[1.0,0.0,np.nan],
          "barrier_reported_quality_or_doctor_unavailability":[0.0,0.0,np.nan],
          "barrier_reported_facility_too_far":[0.0,0.0,np.nan],
          "barrier_reported_long_wait":[0.0,0.0,np.nan],
          "barrier_reported_financial_constraint":[0.0,0.0,np.nan]})
        sample,proportions,binary,_,_=barrier_matrices(frame)
        self.assertEqual(len(sample),2)
        self.assertEqual(proportions[1,0],0.0)
        self.assertEqual(binary[1,0],0)
        self.assertTrue(np.isfinite(proportions).all())

    def test_famd_transform_is_finite_and_reproducible(self):
        x=np.array([[0.,1.],[.2,.8],[.8,.2],[1.,0.]])
        b=np.array([[0,1],[0,1],[1,0],[1,0]])
        scores,variance,_=famd_transform(x,b)
        self.assertTrue(np.isfinite(scores).all())
        self.assertAlmostEqual(float(variance.sum()),1.0)

    def test_clara_pam_reproducibility(self):
        x=np.array([[0,0],[0,0],[1,0],[1,0],[0,1],[0,1],[1,1],[1,1]])
        a=clara_pam(x,2,seed=3,repeats=2,sample_size=8)
        b=clara_pam(x,2,seed=3,repeats=2,sample_size=8)
        self.assertTrue(np.array_equal(a["labels"],b["labels"]))
        self.assertEqual(len(a["medoid_indices"]),2)


class LatentClassTests(unittest.TestCase):
    def test_stepmix_lca_grid_and_posterior_probabilities(self):
        rng=np.random.default_rng(4)
        x=np.vstack([rng.binomial(1,.12,size=(80,3)),rng.binomial(1,.88,size=(80,3))])
        result,models,posterior,params,local=fit_lca_grid(x,["a","b","c"],max_classes=2,n_init=2,seed=9,max_iter=200)
        self.assertEqual(result.n_classes.tolist(),[1,2])
        self.assertTrue(result.converged.all())
        self.assertEqual(posterior[2].shape,(160,2))
        self.assertTrue(np.allclose(posterior[2].sum(axis=1),1))
        self.assertEqual(len(params[2]),3)
        self.assertEqual(len(local.loc[local.n_classes.eq(2)]),3)

    def test_lca_subsample_stability_uses_common_households(self):
        rng=np.random.default_rng(10)
        x=np.vstack([rng.binomial(1,.08,size=(60,3)),rng.binomial(1,.92,size=(60,3))])
        result=lca_subsample_stability(x,2,seed=11,repeats=2,n_init=2)
        self.assertEqual(len(result),2)
        self.assertTrue((result.common_n==96).all())
        self.assertTrue(result.ari_vs_full_sample.between(-1,1).all())


if __name__=="__main__":unittest.main()
