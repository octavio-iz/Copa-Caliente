#!/usr/bin/env python3
"""Work out the 1961-1990 normals again and compare them with baselines.json.

What it does
  1. Reads the 16 host cities and the 48 capitals from index.html, like build_results.py.
  2. Downloads the daily maximum temperature (ERA5 reanalysis, through the Open-Meteo
     archive) for every year needed: June 1 - July 31, or up to July 26 for the capitals.
  3. For each place and each date from June 8 to July 19, averages every daily high
     within 7 days of that date over 1961-1990: 15 days x 30 years = 450 values.
  4. For the host cities, also works out the pre-season numbers (June-July average of
     1991-2020 minus 1961-1990) and the change since the last World Cup in that country.
  5. Prints every difference from baselines.json. It changes nothing unless you add --write.

Run it from the repository folder:
    python3 scripts/build_baselines.py download cities
    python3 scripts/build_baselines.py download capitals
    python3 scripts/build_baselines.py compare
    python3 scripts/build_baselines.py compare --write

The downloads go to normals-raw/ and can be stopped and started again. The free API
allows about 5,000 calls an hour and 10,000 a day, and a request for many places and
days counts as many calls, so the script waits between requests: the host cities take
about an hour and the capitals about an hour and a half.

Needs Python 3.8+ and an internet connection. No extra packages.
Data: Open-Meteo (CC BY 4.0), ERA5 reanalysis by ECMWF / Copernicus.
"""
import http.client
import json
import math
import re
import sys
import time
import urllib.parse
from datetime import date, datetime, timedelta, timezone

from build_results import API, INDEX, MODEL, ROOT, parse_index

RAW = ROOT / "normals-raw"
BASELINES = ROOT / "baselines.json"
FIRST, LAST = date(2026, 6, 8), date(2026, 7, 19)
OLD, NEW = range(1961, 1991), range(1991, 2021)
CALLS_PER_HOUR = 4500


def years_needed(part):
    return range(1961, 2026) if part == "cities" else OLD


def download(part):
    cities, capitals, _ = parse_index()
    points = cities if part == "cities" else capitals
    keys = list(points)
    last = date(1961, 7, 31 if part == "cities" else 26)
    days = (last - date(1961, 6, 1)).days + 1
    host, path = API.split("//")[1].split("/", 1)
    connection = None
    RAW.mkdir(exist_ok=True)
    for year in years_needed(part):
        out = RAW / f"{part}-{year}.json"
        if out.exists():
            continue
        query = urllib.parse.urlencode({
            "latitude": ",".join(str(points[k][0]) for k in keys),
            "longitude": ",".join(str(points[k][1]) for k in keys),
            "start_date": f"{year}-06-01",
            "end_date": f"{year}-{last:%m-%d}",
            "daily": "temperature_2m_max",
            "timezone": "auto",
            "models": MODEL,
        })
        for attempt in range(12):
            try:
                # One connection for all requests: opening a new one each time often hangs.
                connection = connection or http.client.HTTPSConnection(host, timeout=30)
                connection.request("GET", f"/{path}?{query}")
                response = connection.getresponse()
                body = response.read().decode("utf-8")
                if response.status == 200:
                    data = json.loads(body)
                    break
                print(f"  {year}: {response.status} {body[:200]}", file=sys.stderr, flush=True)
                if "Daily" in body:
                    sys.exit("Stopped at the daily limit. Run the same command again tomorrow to carry on.")
                time.sleep(900 if "Hourly" in body else 70)
            except (OSError, http.client.HTTPException) as e:
                print(f"  {year}: {e}", file=sys.stderr, flush=True)
                connection = None
                time.sleep(5)
        else:
            sys.exit("Stopped after 12 tries. Run the same command again to carry on.")
        out.write_text(json.dumps({k: loc["daily"]["temperature_2m_max"] for k, loc in zip(keys, data)}), encoding="utf-8")
        print(part, year, flush=True)
        # Two weeks of data for one place is one call.
        time.sleep(len(keys) * days / 14 / CALLS_PER_HOUR * 3600)


def load(part, years):
    """{place: {year: [daily highs, June 1 first]}}"""
    raw = {}
    for year in years:
        file = RAW / f"{part}-{year}.json"
        if not file.exists():
            sys.exit(f"{file.name} is missing. Run: python3 scripts/build_baselines.py download {part}")
        for key, highs in json.loads(file.read_text(encoding="utf-8")).items():
            raw.setdefault(key, {})[year] = highs
    return raw


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values)


def rounded(x, digits):
    """Round halves up, as the page's JavaScript does."""
    scale = 10 ** digits
    return math.floor(x * scale + 0.5) / scale


def normals(by_year):
    out = {}
    for n in range((LAST - FIRST).days + 1):
        day = FIRST + timedelta(days=n)
        i = (day - date(day.year, 6, 1)).days
        out[day.isoformat()] = rounded(mean(v for y in OLD for v in by_year[y][i - 7:i + 8]), 1)
    return out


def season(by_year, years):
    return mean(v for y in years for v in by_year[y])


def rebuild():
    html = INDEX.read_text(encoding="utf-8")
    country = dict(re.findall(r"^\s*([a-z]{2,3}):\{name:'[^']*'.*?country:'([A-Z]{3})'", html, re.M))
    cities = load("cities", years_needed("cities"))
    capitals = load("capitals", OLD)

    def host_average(code, later, earlier):
        return rounded(mean(season(cities[k], later) - season(cities[k], earlier) for k in cities if country[k] == code), 2)

    recent = range(2016, 2026)
    return {
        "meta": {
            "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "baseline": "1961-1990",
            "window": "±7 days",
            "source": "Open-Meteo ERA5 archive",
            "script": "scripts/build_baselines.py",
            "dates": [FIRST.isoformat(), LAST.isoformat()],
        },
        "cities": {k: normals(v) for k, v in cities.items()},
        "capitals": {k: normals(v) for k, v in capitals.items()},
        "preseason": {c: host_average(c, NEW, OLD) for c in ("USA", "MEX", "CAN")},
        # Latest ten years against the ten years up to the last World Cup in that country.
        "since": {"USA": host_average("USA", recent, range(1985, 1995)), "MEX": host_average("MEX", recent, range(1977, 1987))},
    }


def compare(write):
    new, old = rebuild(), json.loads(BASELINES.read_text(encoding="utf-8"))
    for part in ("cities", "capitals"):
        gaps = []
        for key, days in old[part].items():
            for day, value in days.items():
                gap = round(new[part][key][day] - value, 1)
                if gap:
                    gaps.append((abs(gap), key, day, value, new[part][key][day]))
        total = sum(len(days) for days in old[part].values())
        print(f"{part}: {total - len(gaps)} of {total} normals are the same")
        for _, key, day, was, now in sorted(gaps, reverse=True):
            print(f"  {key} {day}: page {was}, rebuilt {now}")
    for part in ("preseason", "since"):
        for code, value in old[part].items():
            print(f"{part} {code}: page {value}, rebuilt {new[part][code]}")
    if write:
        BASELINES.write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
        print("Saved baselines.json. Now run scripts/check_numbers.py.")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args in (["download", "cities"], ["download", "capitals"]):
        download(args[1])
    elif args in (["compare"], ["compare", "--write"]):
        compare("--write" in args)
    else:
        sys.exit(__doc__)
