# SPDX-License-Identifier: MIT
"""Build an offline, aggregate-only export from a verified version 3 report."""
import argparse
import csv
import io
import json
import math
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[1] / "data"
MSK = timezone(timedelta(hours=3))
REGIONS = ("africa", "asia", "europe", "north-america", "south-america", "oceania", "antarctica")
SLOTS = (0, 9, 13, 17, 21, 24)
DEMAND = {"countries": ("code",), "regions": ("region",), "sizes": ("mb",), "bundles": ("mb", "days")}
RANKS = {"destinations": "code", "volumes": "megabytes", "durations": "days"}
COUNTS = ("orders", "esimOrders", "topUps", "profiles", "multiProfileOrders", "multiProfileEsims")
DELIVERY = ("n", "withinMinute", "within2", "within5", "medianSec", "p90Sec")
ISSUANCE = ("n", "issued", "withoutProfile")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON key")
    return obj


def fields(obj, keys, optional=()):
    require(type(obj) is dict and set(keys) <= obj.keys() <= set(keys) | set(optional),
            "Unexpected or missing fields")


def count(value, least=0, most=2**53 - 1):
    require(type(value) is int and least <= value <= most, "Invalid count")
    return value


def day(value):
    require(type(value) is str, "Expected a date")
    return date.fromisoformat(value)


def cutoff(value):
    require(type(value) is str and re.fullmatch(r"[0-9-]{10}T[0-9:]{8}(?:\.[0-9]{1,6})?Z", value),
            "Expected a UTC timestamp")
    return datetime.fromisoformat(value[:-1] + "+00:00").astimezone(MSK).date()


def groups(rows, keys, total, measure="n"):
    require(type(rows) is list, "Expected an array")
    seen = set()
    remaining = total
    for row in rows:
        fields(row, (*keys, measure))
        remaining -= count(row[measure], 10 if measure == "profiles" else 20, remaining)
        for key in keys:
            value = row[key]
            if key == "code":
                require(type(value) is str and re.fullmatch("[A-Z]{2}", value), "Invalid country")
            elif key == "region":
                require(value in REGIONS, "Invalid region")
            elif key == "slot":
                count(value, 1, 5)
            elif key == "weekday":
                count(value, 1, 7)
            elif key == "mb":
                count(value)
            elif not (key == "megabytes" and value is None):
                count(value, 1)
        label = tuple(row[k] for k in keys)
        require(label not in seen, "Duplicate group")
        seen.add(label)


def validate(raw):
    # The live report also covers usage, support and other research topics.
    # Never copy these branches or arbitrary metadata into the archive.
    selected = ("version", "from", "through", "asOf", *COUNTS, *RANKS, "sales")
    timing = ("topUpsAsOf", "orderTimesExcludeTopUps")
    fields(raw, selected, (*timing, "activation", "early", "usage", "support"))
    data = {k: raw[k] for k in (*selected, *timing) if k in raw}
    require(count(data["version"]) == 3, "Expected version 3")
    first, last = day(data["from"]), day(data["through"])
    require(first <= last == cutoff(data["asOf"]), "Inconsistent dates")
    if "topUpsAsOf" in data:
        require(first <= cutoff(data["topUpsAsOf"]), "Invalid top-up date")
    if "orderTimesExcludeTopUps" in data:
        require(data["orderTimesExcludeTopUps"] is True and "topUpsAsOf" in data, "Invalid time scope")
    orders, new, topups, profiles, multi, cards = [count(data[k]) for k in COUNTS]
    require(new > 0 and orders == new + topups, "Order total mismatch")
    require(profiles >= 20 and multi <= new and profiles == new - multi + cards and
            (cards >= 2 * multi if multi else cards == 0), "eSIM total mismatch")
    for name, key in RANKS.items():
        rows = data[name]
        groups(rows, (key,), profiles, "profiles")
        require(len(rows) <= 3 and rows == sorted(rows, key=lambda r: -r["profiles"]), "Invalid ranking")

    keys = (*DEMAND, "hours", "weekdays", "weeks", "delivery", "issuance")
    fields(data["sales"], keys, ("exits",))
    sales = data["sales"] = {k: data["sales"][k] for k in keys}
    for name, dims in DEMAND.items():
        groups(sales[name], dims, new)
    base = new if data.get("orderTimesExcludeTopUps") else orders
    groups(sales["hours"], ("slot",), base)
    groups(sales["weekdays"], ("weekday",), base)
    end = first - timedelta(days=1)
    remaining = new
    require(type(sales["weeks"]) is list, "Invalid week list")
    for week in sales["weeks"]:
        fields(week, ("from", "through", "n", "regions"))
        monday = day(week["from"])
        require(end < monday and monday.weekday() == 0, "Expected non-overlapping weeks in date order")
        end = day(week["through"])
        require(end == monday + timedelta(days=6) and end < last, "Incomplete week")
        remaining -= count(week["n"], 20, remaining)
        groups(week["regions"], ("region",), week["n"])

    delivery = sales["delivery"]
    if new >= 20:
        fields(delivery, DELIVERY)
        require(count(delivery["n"]) == new, "Delivery base mismatch")
        n = count(delivery["withinMinute"], 0, new)
        n = count(delivery["within2"], n, new)
        count(delivery["within5"], n, new)
        median = delivery["medianSec"]
        require(type(median) in (int, float) and 0 <= median <= count(delivery["p90Sec"])
                and math.isfinite(median), "Inconsistent delivery times")
    else:
        require(delivery is None, "Insufficient delivery sample")
    issuance = sales["issuance"]
    if issuance is not None:
        fields(issuance, ISSUANCE)
        require(count(issuance["issued"]) + count(issuance["withoutProfile"]) <=
                count(issuance["n"], 20, new), "Inconsistent 24-hour issuance")
    return data


def table(columns, rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    return out.getvalue().encode("utf-8-sig")


def build(raw):
    data = validate(raw)
    sales = data["sales"]
    new = data["esimOrders"]
    issued = data.get("orderTimesExcludeTopUps", False)
    timed = new if issued else data["orders"]
    scope = "new_esim_orders" if issued else "all_orders"
    dates = ("from_msk", "through_msk", "issuance_as_of_utc")
    period = (data["from"], data["through"], data["asOf"])
    topups_at = data.get("topUpsAsOf", data["asOf"])
    files = {"orders.json": (json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()}
    files["summary.csv"] = table(
        (*dates, "topups_as_of_utc", "orders", "new_esim_orders", "topups", "profiles",
         "multi_profile_orders", "multi_profile_esims", "time_scope", "delivery_n",
         "within_60s", "within_120s", "within_300s", "median_seconds", "p90_seconds",
         "eligible_24h", "issued_all_24h", "issued_none_24h"),
        [(*period, topups_at, *(data[k] for k in COUNTS), scope,
          *((sales["delivery"] or {}).get(k) for k in DELIVERY),
          *((sales["issuance"] or {}).get(k) for k in ISSUANCE))])

    files["demand.csv"] = table(
        (*dates, "dimension", "country", "region", "data_mb", "days", "orders", "base_orders"),
        [(*period, name, r.get("code"), r.get("region"), r.get("mb"), r.get("days"), r["n"], new)
         for name in DEMAND for r in sales[name]])

    weeks = []
    for w in sales["weeks"]:
        span = (w["from"], w["through"], data["asOf"])
        weeks.append((*span, "total", None, w["n"]))
        weeks.extend((*span, "region", r["region"], r["n"]) for r in w["regions"])
    files["weekly.csv"] = table(
        ("week_from_msk", "week_through_msk", "issuance_as_of_utc", "level", "region", "orders"), weeks)

    times = []
    for r in sales["hours"]:
        i = r["slot"]
        times.append(("hours", SLOTS[i - 1], SLOTS[i], None, r["n"]))
    times.extend(("weekdays", None, None, r["weekday"], r["n"]) for r in sales["weekdays"])
    files["order_times.csv"] = table(
        (*dates, "topups_as_of_utc", "time_scope", "dimension", "start_hour_msk",
         "end_hour_msk", "weekday_msk", "orders", "base_orders"),
        [(*period, topups_at, scope, *r, timed) for r in times])

    files["profile_rankings.csv"] = table(
        (*dates, "dimension", "rank", "country", "data_mb", "days", "profiles", "base_profiles"),
        [(*period, name, rank, r.get("code"), r.get("megabytes") or 0 if name == "volumes" else None,
          r.get("days"), r["profiles"], data["profiles"])
         for name in RANKS for rank, r in enumerate(data[name], 1)])
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=OUTPUT / "orders.json")
    parser.add_argument("--check", action="store_true", help="Check all artifacts without writing")
    parser.add_argument("--output", type=Path, default=OUTPUT, help="Dedicated output directory")
    args = parser.parse_args()
    try:
        raw = json.loads(args.source.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        files = build(raw)
        if args.output.exists():
            require(not {p.name for p in args.output.iterdir()} - files.keys(), "Unexpected output files")
        if not args.check:
            args.output.mkdir(exist_ok=True, parents=True)
        for name, payload in files.items():
            path = args.output / name
            if not args.check:
                path.write_bytes(payload)
            require(path.read_bytes() == payload, f"File mismatch in {name}")
            print(name, len(payload), "bytes")
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
