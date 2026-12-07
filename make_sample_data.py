"""Generate SIMULATED sample surveys for the map, plus data/experiments.json.

The boat track follows the west-bank ghats of the Ganga at Varanasi
(approximate coordinates, offset ~70 m into the channel). Every value is
made up: a smooth background, a warm patch mid-stretch and a drain-like
plume near the south end. Replace data/ with your own runs.

    python3 tools/make_sample_data.py
"""
import csv, json, math, random
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data"
IST = timezone(timedelta(hours=5, minutes=30))

# south -> north along the bank (lat, lon), approximate
BANK = [(25.2780, 83.0060), (25.2867, 83.0068), (25.2950, 83.0076), (25.3011, 83.0089),
        (25.3068, 83.0106), (25.3110, 83.0139), (25.3150, 83.0173), (25.3190, 83.0230),
        (25.3222, 83.0300), (25.3245, 83.0355)]
OFFSET_M = 70


def metres(lat0):
    return 111320.0, 111320.0 * math.cos(math.radians(lat0))


def track(n):
    ky, kx = metres(BANK[0][0])
    seg = [math.hypot((b[0] - a[0]) * ky, (b[1] - a[1]) * kx) for a, b in zip(BANK, BANK[1:])]
    total = sum(seg)
    pts = []
    for i in range(n):
        s = total * i / (n - 1)
        j = 0
        while j < len(seg) - 1 and s > seg[j]:
            s -= seg[j]; j += 1
        a, b = BANK[j], BANK[j + 1]
        f = s / seg[j]
        lat = a[0] + (b[0] - a[0]) * f
        lon = a[1] + (b[1] - a[1]) * f
        dy, dx = (b[0] - a[0]) * ky, (b[1] - a[1]) * kx
        L = math.hypot(dx, dy)
        # right-hand normal (into the river when heading north on the west bank)
        nx, ny = dy / L, -dx / L
        lat += ny * OFFSET_M / ky
        lon += nx * OFFSET_M / kx
        pts.append((lat, lon, total * i / (n - 1) / total))
    return pts


def survey(seed, start, strength, n=420):
    rnd = random.Random(seed)
    rows = []
    for i, (lat, lon, u) in enumerate(track(n)):
        weave = rnd.gauss(0, 12)  # boat wanders across the channel a little
        lat += weave / 111320 * 0.6
        lon += weave / 111320 * 0.8
        warm = math.exp(-((u - 0.42) / 0.05) ** 2)
        plume = math.exp(-((u - 0.10) / 0.07) ** 2)
        north = u
        rows.append({
            "time": (start + timedelta(seconds=5 * i)).isoformat(timespec="seconds"),
            "lat": round(lat + rnd.gauss(0, 2e-6), 6),
            "lon": round(lon + rnd.gauss(0, 2e-6), 6),
            "temp_c": round(19.05 + 0.25 * north + 0.75 * strength * warm + rnd.gauss(0, 0.04), 2),
            "ph": round(7.95 - 0.35 * strength * plume - 0.05 * north + rnd.gauss(0, 0.03), 2),
            "do_mg_l": round(8.6 - 3.1 * strength * plume - 0.3 * warm + rnd.gauss(0, 0.15), 2),
            "turbidity_ntu": round(22 + 95 * strength * plume + 8 * north + abs(rnd.gauss(0, 3)), 1),
            "ec_us_cm": round(310 + 520 * strength * plume + 25 * north + rnd.gauss(0, 8), 0),
        })
    return rows


def main():
    OUT.mkdir(exist_ok=True)
    runs = [("ganga-varanasi-2026-01-14", datetime(2026, 1, 14, 9, 10, tzinfo=IST), 1.0, 11),
            ("ganga-varanasi-2026-02-11", datetime(2026, 2, 11, 8, 40, tzinfo=IST), 0.7, 12),
            ("ganga-varanasi-2026-03-18", datetime(2026, 3, 18, 9, 30, tzinfo=IST), 0.45, 13)]
    manifest = {"parameters": {
        "temp_c": {"label": "Temperature", "unit": "°C"},
        "ph": {"label": "pH", "unit": ""},
        "do_mg_l": {"label": "Dissolved oxygen", "unit": "mg/L"},
        "turbidity_ntu": {"label": "Turbidity", "unit": "NTU"},
        "ec_us_cm": {"label": "Conductivity", "unit": "µS/cm"}},
        "experiments": []}
    for eid, start, strength, seed in runs:
        rows = survey(seed, start, strength)
        with open(OUT / f"{eid}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        manifest["experiments"].append({
            "id": eid, "river": "River Ganga", "place": "Varanasi",
            "date": start.date().isoformat(), "file": f"data/{eid}.csv",
            "note": "Simulated sample data on an approximate track"})
    (OUT / "experiments.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print("wrote", len(runs), "surveys to", OUT)


if __name__ == "__main__":
    main()
