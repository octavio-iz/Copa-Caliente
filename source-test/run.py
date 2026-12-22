"""Which data source reproduces the normals in baselines.json? Four host cities, 1961-1990."""
import json, sys, time, urllib.parse, urllib.request
sys.path.insert(0, "scripts")
from build_results import API, parse_index
cities, _, _ = parse_index()
keys = ["tor", "sfo", "mex", "atl"]
variants = {
    "era5_nearest": {"models": "era5", "cell_selection": "nearest"},
    "era5_noelev": {"models": "era5", "elevation": "nan,nan,nan,nan"},
    "default": {},
    "seamless": {"models": "era5_seamless"},
    "land": {"models": "era5_land"},
}
out = {}
for name, extra in variants.items():
    out[name] = {}
    for period in [(y, "06-01", "07-31") for y in range(1961, 1991)] + [(2026, "06-11", "07-19")]:
        q = {"latitude": ",".join(str(cities[k][0]) for k in keys), "longitude": ",".join(str(cities[k][1]) for k in keys),
             "start_date": f"{period[0]}-{period[1]}", "end_date": f"{period[0]}-{period[2]}", "daily": "temperature_2m_max", "timezone": "auto", **extra}
        for attempt in range(4):
            try:
                with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(q), timeout=60) as r:
                    data = json.load(r)
                break
            except Exception as e:
                print(name, period[0], e, getattr(e, "read", lambda: b"")()[:200], flush=True)
                time.sleep(30)
        else:
            break
        out[name][period[0]] = {k: {"highs": d["daily"]["temperature_2m_max"], "at": [d["latitude"], d["longitude"], d.get("elevation")]} for k, d in zip(keys, data)}
        time.sleep(1.9)
    print(name, len(out[name]), flush=True)
    json.dump(out, open("source-test/out.json", "w"))
