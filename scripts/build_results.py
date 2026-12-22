#!/usr/bin/env python3
"""Build results.json for La Copa Caliente from the Open-Meteo ERA5 archive.

What it does
  1. Reads the 16 host cities, the 48 capitals and the 104 matches from index.html,
     so the page and this script always use the same list.
  2. Asks the Open-Meteo historical weather API (ERA5 reanalysis) for the daily
     maximum temperature and the daily maximum apparent ("feels like") temperature
     at every host city, June 11 - July 19, 2026.
  3. Asks for the daily maximum temperature at every capital on the same dates.
  4. Saves results.json next to index.html. The page reads that file and never calls
     a forecast service.

Run it from the repository folder:
    python3 scripts/build_results.py

Needs Python 3.8+ and an internet connection. No extra packages.
Data: Open-Meteo (CC BY 4.0), ERA5 reanalysis by ECMWF / Copernicus.
"""
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
OUT = ROOT / "results.json"

API = "https://archive-api.open-meteo.com/v1/archive"
MODEL = "era5"  # same reanalysis family as baselines.json ("Open-Meteo ERA5 archive")
START, END = "2026-06-11", "2026-07-19"


def parse_index():
    html = INDEX.read_text(encoding="utf-8")
    cities = {}
    for m in re.finditer(r"^\s*([a-z]{2,3}):\{name:'[^']*'.*?lat:(-?[\d.]+), lon:(-?[\d.]+)", html, re.M):
        cities[m.group(1)] = (float(m.group(2)), float(m.group(3)))
    capitals = {}
    for m in re.finditer(r"^\s*([A-Z]{3}):\{name:.*?capital:.*?lat:(-?[\d.]+), lon:(-?[\d.]+)", html, re.M):
        capitals[m.group(1)] = (float(m.group(2)), float(m.group(3)))
    matches = []
    for m in re.finditer(r"\{id:(\d+), date:'(\d{4}-\d\d-\d\d)', city:'([a-z]+)'(.*?)\}", html):
        tc = re.search(r"tc:\[([^\]]*)\]", m.group(4))
        teams = re.findall(r"'([A-Z]{3})'", tc.group(1)) if tc else []
        matches.append({"id": int(m.group(1)), "date": m.group(2), "city": m.group(3), "tc": teams})
    if len(cities) != 16 or len(capitals) != 48 or len(matches) != 104:
        sys.exit(f"index.html parse check failed: {len(cities)} cities, {len(capitals)} capitals, {len(matches)} matches")
    return cities, capitals, matches


def fetch(points, variables):
    """One archive request for several points. Returns a list of {date: values}."""
    q = {
        "latitude": ",".join(str(p[0]) for p in points),
        "longitude": ",".join(str(p[1]) for p in points),
        "start_date": START,
        "end_date": END,
        "daily": ",".join(variables),
        "timezone": "auto",
        "models": MODEL,
    }
    url = API + "?" + urllib.parse.urlencode(q)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = json.load(r)
            break
        except Exception as e:  # network hiccup or rate limit
            if attempt == 3:
                raise
            print(f"  retrying after error: {e}", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    data = data if isinstance(data, list) else [data]
    out = []
    for loc in data:
        d = loc["daily"]
        out.append({t: {v: d[v][i] for v in variables} for i, t in enumerate(d["time"])})
    return out


def r1(x):
    return None if x is None else round(x, 1)


def main():
    cities, capitals, matches = parse_index()

    print("Host cities ...")
    ck = list(cities)
    city_days = dict(zip(ck, fetch([cities[k] for k in ck], ["temperature_2m_max", "apparent_temperature_max"])))

    print("Capitals ...")
    tk = list(capitals)
    cap_days = {}
    for i in range(0, len(tk), 16):  # small batches are kinder to the free API
        chunk = tk[i:i + 16]
        cap_days.update(zip(chunk, fetch([capitals[k] for k in chunk], ["temperature_2m_max"])))
        time.sleep(1)

    res_matches, missing = {}, []
    for m in matches:
        day = city_days[m["city"]].get(m["date"], {})
        tmax, feels = r1(day.get("temperature_2m_max")), r1(day.get("apparent_temperature_max"))
        if tmax is None:
            missing.append(m["id"])
        res_matches[str(m["id"])] = {"date": m["date"], "city": m["city"], "tmax": tmax, "feels_max": feels}

    res_caps = {}
    for code in tk:
        dates = sorted({m["date"] for m in matches if code in m["tc"]})
        res_caps[code] = {d: r1(cap_days[code].get(d, {}).get("temperature_2m_max")) for d in dates}

    out = {
        "meta": {
            "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": "Open-Meteo historical weather API, ERA5 reanalysis (ECMWF / Copernicus), CC BY 4.0",
            "endpoint": API,
            "model": MODEL,
            "period": [START, END],
            "timezone": "local time of each point",
            "variables": {
                "tmax": "daily maximum 2 m air temperature, °C",
                "feels_max": "daily maximum apparent temperature (Open-Meteo's feels-like, from temperature, humidity and wind), °C",
            },
            "matches_missing_data": missing,
        },
        "matches": res_matches,
        "capitals": res_caps,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Saved {OUT.name}: {104 - len(missing)} of 104 matches have a temperature.")
    if missing:
        print("No data for matches:", missing)


if __name__ == "__main__":
    main()
