# SPDX-License-Identifier: MIT
"""Run with python3 -B -m unittest discover -s scripts."""
import csv
import io
import json
import unittest
from copy import deepcopy

from build import OUTPUT, build, unique_keys


def rows(files, name):
    return list(csv.DictReader(io.StringIO(files[name].decode("utf-8-sig"))))


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((OUTPUT / "orders.json").read_text(encoding="utf-8"),
                               object_pairs_hook=unique_keys)

    def test_published_files_match_the_archived_json(self):
        files = build(self.data)
        for name, payload in files.items():
            self.assertEqual(payload, (OUTPUT / name).read_bytes())
        summary, = rows(files, "summary.csv")
        self.assertEqual(int(summary["new_esim_orders"]) + int(summary["topups"]), int(summary["orders"]))
        self.assertEqual(int(summary["profiles"]), int(summary["new_esim_orders"]) -
                         int(summary["multi_profile_orders"]) + int(summary["multi_profile_esims"]))

    def test_distinct_cutoffs_and_timing_populations(self):
        self.data["topUpsAsOf"] = self.data["asOf"]
        self.data["orderTimesExcludeTopUps"] = True
        self.data["sales"]["hours"] = [{"slot": 5, "n": self.data["esimOrders"]}]
        self.data["sales"]["weekdays"] = []
        row, = rows(build(self.data), "order_times.csv")
        self.assertEqual((row["start_hour_msk"], row["end_hour_msk"]), ("21", "24"))
        self.assertEqual(row["time_scope"], "new_esim_orders")
        self.assertEqual(int(row["base_orders"]), self.data["esimOrders"])
        del self.data["orderTimesExcludeTopUps"]
        del self.data["topUpsAsOf"]
        row, = rows(build(self.data), "order_times.csv")
        self.assertEqual(row["time_scope"], "all_orders")
        self.assertEqual(int(row["base_orders"]), self.data["orders"])
        self.assertEqual(row["topups_as_of_utc"], row["issuance_as_of_utc"])

    def test_unlimited_is_zero_mb_in_both_csv_tables(self):
        self.data["volumes"] = [{"megabytes": None, "profiles": 20}]
        self.data["sales"]["sizes"] = [{"mb": 0, "n": 20}]
        files = build(self.data)
        for name, dimension in (("demand.csv", "sizes"), ("profile_rankings.csv", "volumes")):
            match, = (r for r in rows(files, name) if r["dimension"] == dimension)
            self.assertEqual(match["data_mb"], "0")

    def test_unavailable_topups_are_not_zero(self):
        self.data.update(orders=None, topUps=None)
        with self.assertRaises(ValueError):
            build(self.data)
        self.data.update(orders=self.data["esimOrders"], topUps=0)
        self.data["sales"].update(hours=[], weekdays=[])
        self.assertEqual(rows(build(self.data), "summary.csv")[0]["topups"], "0")

    def test_unknown_fields_and_unsuitable_values_are_rejected(self):
        bad = ({"unknown": "hidden"}, {"orders": self.data["orders"] + 1},
               {"profiles": self.data["profiles"] + 1}, {"multiProfileOrders": False},
               {"through": "2001-01-01"}, {"version": 4}, {"asOf": "=formula"})
        for change in bad:
            with self.subTest(change=change), self.assertRaises(ValueError):
                build({**self.data, **change})
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}', object_pairs_hook=unique_keys)

    def test_other_sections_are_not_exported(self):
        original = build(self.data)
        self.data.update(usage={"ignored": True}, support={"ignored": True})
        self.data["sales"]["exits"] = [{"ignored": True}]
        self.assertEqual(build(self.data), original)

    def test_groups_respect_privacy_thresholds_and_totals(self):
        for change in [
            {"countries": [{"code": "TR", "n": 19}]},
            {"countries": [{"code": "TR", "n": 20, "unexpected": 1}]},
            {"countries": [{"code": "=X", "n": 20}]},
            {"countries": [{"code": "TR", "n": 20}] * 2},
            {"hours": [{"slot": 1, "n": self.data["orders"] + 1}]},
            {"weeks": [{"from": "2026-10-19", "through": "2026-10-24", "n": 20, "regions": []}]},
            {"issuance": {"n": 20, "issued": 19, "withoutProfile": 2}},
        ]:
            data = deepcopy(self.data)
            data["sales"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                build(data)


if __name__ == "__main__":
    unittest.main()
