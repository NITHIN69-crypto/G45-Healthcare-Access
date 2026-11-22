import unittest
import json

import pandas as pd

from ml_engine.data_pipeline import (
    HOUSEHOLD_KEY,
    PipelineError,
    _count_series,
    _reason_aggregate,
    aggregate_household_features,
    household_keys,
    missingness_rows,
)


def make_record(key, **values):
    record = dict(zip(HOUSEHOLD_KEY, key))
    record.update(values)
    return record


def with_meta(frame):
    frame = frame.copy()
    frame["_household_key"] = [json.dumps(k, separators=(",", ":")) if k is not None else None for k in household_keys(frame)]
    frame["_key_complete"] = frame["_household_key"].map(lambda x: x is not None)
    frame["_grain_unique"] = True
    return frame


class HouseholdKeyTests(unittest.TestCase):
    def test_full_key_is_tuple_of_all_16_string_fields(self):
        key = tuple(str(i) for i in range(16))
        frame = pd.DataFrame([make_record(key)])
        self.assertEqual(household_keys(frame), [key])

    def test_incomplete_key_is_not_partially_built(self):
        row = make_record(tuple(str(i) for i in range(16)))
        row["suno"] = ""
        self.assertEqual(household_keys(pd.DataFrame([row])), [None])

    def test_missing_key_column_fails_clearly(self):
        with self.assertRaises(PipelineError):
            household_keys(pd.DataFrame({"rnd": ["80"]}))


class MissingnessTests(unittest.TestCase):
    def test_blank_barrier_response_is_reported_not_converted_to_no(self):
        frame = pd.DataFrame({"b8i13": ["", "3"], "other": ["", "x"]})
        result = {row["field"]: row for row in missingness_rows(5, frame)}
        self.assertEqual(result["b8i13"]["blank_count"], 1)
        self.assertIn("not recoded as no barrier", result["b8i13"]["interpretation"])
        self.assertIn("blank retained", result["other"]["interpretation"])


class AggregationTests(unittest.TestCase):
    def test_answered_denominator_and_share(self):
        key = json.dumps(tuple(str(i) for i in range(16)), separators=(",", ":"))
        frame = pd.DataFrame([
            {"_household_key": key, "_key_complete": True, "_grain_unique": True, "reason": "3"},
            {"_household_key": key, "_key_complete": True, "_grain_unique": True, "reason": ""},
            {"_household_key": key, "_key_complete": True, "_grain_unique": True, "reason": "5"},
        ])
        result = _reason_aggregate(frame, "access", "reason", {"3": "far", "5": "cost"})
        self.assertEqual(result.loc[key, "access_answered_count"], 2)
        self.assertEqual(result.loc[key, "access_far_share"], 0.5)
        self.assertEqual(result.loc[key, "access_cost_share"], 0.5)

    def test_duplicate_event_identifier_is_not_double_counted(self):
        key = tuple(f"k{i}" for i in range(16))
        h1 = with_meta(pd.DataFrame([make_record(key, mult="10000", hhsz="2", umce="5000", b5i3="1", b5i4="1")]))
        tables = {1: h1}
        tables[2] = with_meta(pd.DataFrame([make_record(key, b3c9="1", b3c1="01")]))
        tables[3] = with_meta(pd.DataFrame([make_record(key, b4c8="", b4c1="91")]))
        tables[4] = with_meta(pd.DataFrame([
            make_record(key, b6i1="01", b6i7="1", b6i8="3", b7i18="1", b7i13="100", b7i15="500", b7i16="0"),
            make_record(key, b6i1="01", b6i7="1", b6i8="3", b7i18="1", b7i13="100", b7i15="500", b7i16="0"),
        ]))
        tables[4].loc[1, "_grain_unique"] = False
        tables[5] = with_meta(pd.DataFrame([make_record(key, b8i1="01", b8i12="1", b8i13="3", b8i14="", b9i22="1", b9i17="20", b9i19="100", b9i20="0")]))
        tables[6] = with_meta(pd.DataFrame([make_record(key, b10i1="01")]))
        tables[7] = with_meta(pd.DataFrame([make_record(key, b11c1="01", b11c3="1")]))
        result = aggregate_household_features(tables, h1)
        self.assertEqual(len(result), 1)
        self.assertEqual(int(result.loc[0, "hospitalisation_episode_count"]), 1)
        self.assertEqual(result.loc[0, "hospital_public_nonuse_facility_too_far_count"], 1)

    def test_count_summary_excludes_duplicate_marked_rows(self):
        key = json.dumps(tuple(str(i) for i in range(16)), separators=(",", ":"))
        frame = pd.DataFrame([
            {"_household_key": key, "_key_complete": True, "_grain_unique": True},
            {"_household_key": key, "_key_complete": True, "_grain_unique": False},
        ])
        self.assertEqual(int(_count_series(frame, "n").loc[key, "n"]), 1)


if __name__ == "__main__":
    unittest.main()


