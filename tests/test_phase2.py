import unittest
import numpy as np
import pandas as pd

from ml_engine.clustering.clustering_utils import (
    HOUSEHOLD_KEY, ReadinessError, build_geographic_cohort, exact_key_mask,
    prepare_categories, prepare_numeric,
)
from ml_engine.clustering.evaluation import adjusted_rand_index, silhouette_score_sample
from ml_engine.clustering.feature_engineering import build_features
from ml_engine.clustering.kmeans_baseline import fit_kmeans
from ml_engine.clustering.kprototypes_model import fit_kprototypes
from ml_engine.clustering.phase2_data import barrier_row


def row(**kwargs):
    base = {key: "1" for key in HOUSEHOLD_KEY}
    base.update(kwargs)
    return base


class CohortTests(unittest.TestCase):
    def test_geography_uses_state_and_sector_codes(self):
        data = pd.DataFrame([row(st="27", sec="1"), row(st="27", sec="2"), row(st="99", sec="1")])
        cohort, stats = build_geographic_cohort(data)
        self.assertEqual(len(cohort), 1)
        self.assertEqual(stats["maharashtra_rural_households"], 1)

    def test_incomplete_and_duplicate_keys_are_visible(self):
        incomplete = row(st="27", sec="1", suno="")
        c, stats = build_geographic_cohort(pd.DataFrame([incomplete]))
        self.assertEqual(stats["incomplete_key_households"], 1)
        duplicate = pd.DataFrame([row(st="27", sec="1"), row(st="27", sec="1")])
        with self.assertRaises(ReadinessError):
            build_geographic_cohort(duplicate)

    def test_exact_key_linkage_never_partial_matches(self):
        cohort, _ = build_geographic_cohort(pd.DataFrame([row(st="27", sec="1")]))
        events = pd.DataFrame([row(st="27", sec="1"), row(st="27", sec="1", suno="")])
        complete, exact = exact_key_mask(events, cohort)
        self.assertEqual(complete.tolist(), [True, False])
        self.assertEqual(exact.tolist(), [True, False])


class FeatureTests(unittest.TestCase):
    def test_skip_aware_barrier_denominator_keeps_blank_as_missing(self):
        eligible=pd.DataFrame([{**row(suno="1"),"answer":"1"},{**row(suno="2"),"answer":""}])
        result=barrier_row("test","reported_barrier",4,"answer","test definition",eligible,{"1"},"1","eligible branch",2)
        self.assertEqual(result["eligible_households"],2)
        self.assertEqual(result["households_with_valid_responses"],1)
        self.assertEqual(result["households_reporting_barrier"],1)
        self.assertEqual(result["eligible_events_with_blank_response"],1)
        self.assertEqual(result["household_missingness_percentage"],50.0)

    def test_barrier_response_eligibility_and_denominator(self):
        cohort, _ = build_geographic_cohort(pd.DataFrame([row(st="27", sec="1", b5i3="2", b5i4="1", hhsz="4")]))
        l4 = pd.DataFrame([{**row(st="27",sec="1"),"b6i7":"2","b6i8":"3","b6i1":"1","b7i15":"100","b7i13":"10","b7i12":"20","b7i8":"10","b7i16":"0"}])
        l5 = pd.DataFrame(columns=HOUSEHOLD_KEY+[
            "b8i12","b8i13","b8i11","b8i14","b8i1","b9i12","b9i13","b9i16","b9i17","b9i19","b9i20","b9i22"])
        features, numeric, categorical, _ = build_features(cohort,{4:l4,5:l5})
        self.assertTrue(bool(features.eligible_for_barrier_clustering.iloc[0]))
        self.assertAlmostEqual(float(features.barrier_share_facility_too_far.iloc[0]),1.0)
        self.assertIn("social_group_category",categorical)
        self.assertNotIn("st",numeric)

    def test_missing_numeric_and_nominal_preparation(self):
        df=pd.DataFrame({"x":[1,None,3],"group":["a",None,"b"]})
        x,names,fills=prepare_numeric(df,["x"],include_missing_indicators=True)
        c,cnames,cfills=prepare_categories(df,["group"])
        self.assertTrue(np.isfinite(x).all())
        self.assertIn("x__missing",names)
        self.assertEqual(c[1,0],"__not_observed__")
        self.assertEqual(c.dtype,object)


class ModelTests(unittest.TestCase):
    def test_clustering_metrics_and_reproducibility(self):
        x=np.array([[0.,0.],[0.1,0.],[5.,5.],[5.1,5.]])
        a=fit_kmeans(x,2,seed=7)
        b=fit_kmeans(x,2,seed=7)
        self.assertTrue(np.array_equal(a.labels,b.labels))
        self.assertAlmostEqual(adjusted_rand_index(a.labels,b.labels),1.0)
        self.assertGreater(silhouette_score_sample(x,np.empty((4,0),object),a.labels,"euclidean",sample_size=4),0.8)

    def test_mixed_kprototypes_reproducible(self):
        x=np.array([[0.],[.1],[5.],[5.1]])
        c=np.array([["a"],["a"],["b"],["b"]],dtype=object)
        a=fit_kprototypes(x,c,2,seed=4)
        b=fit_kprototypes(x,c,2,seed=4)
        self.assertTrue(np.array_equal(a.labels,b.labels))
        self.assertEqual(len(np.unique(a.labels)),2)


if __name__ == "__main__":
    unittest.main()
