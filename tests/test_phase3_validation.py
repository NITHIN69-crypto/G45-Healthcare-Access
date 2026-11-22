import unittest

import numpy as np
import pandas as pd

from ml_engine.clustering.phase3_validation import align_labels, fit_discovery_predict_validation, psu_holdout


class RecordingModel:
    def fit(self, x):
        self.fit_rows = len(x)
        self.fit_values = np.asarray(x).copy()
        return self

    def predict_proba(self, x):
        x = np.asarray(x)
        return np.column_stack([np.full(len(x), .6), np.full(len(x), .4)])


class Phase3ValidationTests(unittest.TestCase):
    def test_hungarian_alignment_recovers_permuted_labels(self):
        reference = np.array([0, 0, 1, 1, 2, 2])
        candidate = np.array([2, 2, 0, 0, 1, 1])
        aligned, mapping = align_labels(reference, candidate)
        self.assertTrue(np.array_equal(reference, aligned))
        self.assertEqual(len(mapping), 3)

    def test_psu_split_has_no_household_or_psu_leakage(self):
        rows = []
        for stratum in range(4):
            for psu in range(4):
                for hh in range(3):
                    rows.append({"rnd": 80, "samp": 1, "st": 27, "sec": 1, "fsu": stratum*10+psu,
                                 "strm": stratum, "sstrm": 1, "hhd": hh})
        frame = pd.DataFrame(rows)
        train, valid, info = psu_holdout(frame, 7)
        self.assertFalse(set(frame.iloc[train].fsu) & set(frame.iloc[valid].fsu))
        self.assertEqual(len(train)+len(valid), len(frame))
        self.assertEqual(info["singleton_strata_psus_discovery_only"], 0)

    def test_validation_rows_are_predicted_but_never_fit(self):
        x = np.arange(20).reshape(10, 2)
        train = np.array([0, 1, 2, 3, 4, 5])
        validation = np.array([6, 7, 8, 9])
        model, p_train, p_valid = fit_discovery_predict_validation(RecordingModel(), x, train, validation)
        self.assertEqual(model.fit_rows, len(train))
        self.assertTrue(np.array_equal(model.fit_values, x[train]))
        self.assertEqual(p_train.shape[0], len(train))
        self.assertEqual(p_valid.shape[0], len(validation))
        with self.assertRaises(ValueError):
            fit_discovery_predict_validation(RecordingModel(), x, train, np.array([5, 6]))


if __name__ == "__main__":
    unittest.main()
