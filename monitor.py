"""Summarize scheduled camera check-ins without assuming why data is missing."""
import argparse
import csv
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path


def utc_time(value):
    timestamp = datetime.fromisoformat(value)
    if timestamp.utcoffset() is None:
        raise ValueError("All timestamps must include a UTC offset.")
    return timestamp.astimezone(timezone.utc)


def evaluate(schedule, rows):
    cameras = schedule["cameras"]
    if not cameras or len(set(cameras)) != len(cameras):
        raise ValueError("Schedule must contain unique camera names.")
    start, end = utc_time(schedule["start"]), utc_time(schedule["end"])
    step = timedelta(minutes=schedule["interval_minutes"])
    if end <= start or step <= timedelta(0) or (end - start) % step:
        raise ValueError("The reporting window must contain whole positive intervals.")
    count = (end - start) // step
    slots = {start + index * step for index in range(count)}
    observed = {}
    for row in rows:
        camera, when = row["camera"], utc_time(row["timestamp"])
        key = (camera, when)
        if camera not in cameras or when not in slots:
            raise ValueError(f"Unexpected camera or time: {camera} {when.isoformat()}")
        if key in observed:
            raise ValueError(f"Duplicate check-in: {camera} {when.isoformat()}")
        if row["status"] not in {"online", "offline"}:
            raise ValueError(f"Unexpected status: {row['status']}")
        observed[key] = row["status"]

    summaries = []
    for camera in cameras:
        missing = []
        offline = []
        counts = Counter()
        for when in sorted(slots):
            state = observed.get((camera, when), "missing")
            counts[state] += 1
            if state == "offline":
                offline.append(when)
            elif state == "missing":
                missing.append(when)
        known = counts["online"] + counts["offline"]
        summaries.append({
            "camera": camera, "expected": count, "online": counts["online"],
            "offline": offline, "missing": missing,
            "coverage": known / count,
            "online_share": counts["online"] / known if known else None,
        })
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schedule", type=Path, default=Path("schedule.json"))
    parser.add_argument("--checkins", type=Path, default=Path("checkins.csv"))
    args = parser.parse_args()
    try:
        schedule = json.loads(args.schedule.read_text(encoding="utf-8-sig"))
        with args.checkins.open(encoding="utf-8-sig", newline="") as file:
            findings = evaluate(schedule, csv.DictReader(file))
    except (OSError, KeyError, ValueError) as error:
        parser.error(str(error))

    print("Camera check-in report (UTC)")
    for row in findings:
        offline, missing = row["offline"], row["missing"]
        share = row["online_share"]
        online_share = "N/A" if share is None else f"{share:.1%}"
        print(f"{row['camera']}: {row['online']} online, {len(offline)} offline, "
              f"{len(missing)} missing / {row['expected']} scheduled")
        print(f"  Check-in coverage: {row['coverage']:.1%}; online among received: {online_share}")
        for label, timestamps in (("Offline reports", offline), ("Missing reports", missing)):
            if timestamps:
                print(f"  {label}: " + ", ".join(t.strftime("%H:%M") for t in timestamps))
    print("Check-ins are samples, not proof of continuous uptime or exact outage length.")


if __name__ == "__main__":
    main()
