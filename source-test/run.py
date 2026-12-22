"""Which data source reproduces the normals in baselines.json? Four host cities, 1961-1990."""
import http.client, json, sys, time, urllib.parse
sys.path.insert(0, "scripts")
from build_results import API, parse_index
cities, _, _ = parse_index()
keys = ["tor", "sfo", "mex", "atl"]
variants = {
    "era5_nearest": {"models": "era5", "cell_selection": "nearest"},
    "default": {},
    "seamless": {"models": "era5_seamless"},
    "land": {"models": "era5_land"},
}
out = {}
want = sys.argv[1]
variants = {want: variants[want]}
conn = None
for name, extra in variants.items():
    out[name] = {}
    for period in [(y, "06-01", "07-31") for y in range(1961, 1991)] + [(2026, "06-11", "07-19")]:
        q = {"latitude": ",".join(str(cities[k][0]) for k in keys), "longitude": ",".join(str(cities[k][1]) for k in keys),
             "start_date": f"{period[0]}-{period[1]}", "end_date": f"{period[0]}-{period[2]}", "daily": "temperature_2m_max", "timezone": "auto", **extra}
        for attempt in range(12):
            try:
                conn = conn or http.client.HTTPSConnection("archive-api.open-meteo.com", timeout=12)
                conn.request("GET", "/v1/archive?" + urllib.parse.urlencode(q))
                r = conn.getresponse()
                body = r.read()
                if r.status != 200:
                    raise OSError(f"{r.status} {body[:200]}")
                data = json.loads(body)
                break
            except (OSError, http.client.HTTPException) as e:
                print(name, period[0], e, flush=True)
                conn = None
                time.sleep(4)
        else:
            break
        out[name][period[0]] = {k: {"highs": d["daily"]["temperature_2m_max"], "at": [d["latitude"], d["longitude"], d.get("elevation")]} for k, d in zip(keys, data)}
        time.sleep(1.9)
        json.dump(out, open(f"source-test/out-{name}.json", "w"))
    print(name, len(out[name]), flush=True)
