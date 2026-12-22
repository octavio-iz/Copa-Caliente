#!/usr/bin/env python3
"""Work out the main numbers again and check the places where they are typed by hand.

Reads index.html, baselines.json and results.json. Run it from the repository folder
after any change to a match date or to results.json:
    python3 scripts/check_numbers.py

It stops with an error if the link-preview text or the no-JavaScript text in
index.html disagrees with the data. The share card (copa-caliente-card.png) is a
picture, so compare it by eye with the host averages printed here.
"""
import json
import re
import sys

from build_results import INDEX, ROOT, parse_index


def mean(values):
    return sum(values) / len(values)


def signed(value):
    return f"{value:+.1f}"


def main():
    cities, capitals, matches = parse_index()
    html = INDEX.read_text(encoding="utf-8")
    base = json.loads((ROOT / "baselines.json").read_text(encoding="utf-8"))
    results = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    country = dict(re.findall(r"^\s*([a-z]{2,3}):\{name:'[^']*'.*?country:'([A-Z]{3})'", html, re.M))

    problems = []
    hosts = {"CAN": [], "MEX": [], "USA": []}
    capital_days = {code: {} for code in capitals}
    for m in matches:
        got = results["matches"][str(m["id"])]
        if got.get("date", m["date"]) != m["date"]:
            problems.append(f"match {m['id']}: results.json has {got['date']}, index.html has {m['date']}")
        hosts[country[m["city"]]].append(round(got["tmax"] - base["cities"][m["city"]][m["date"]], 1))
        for code in m["tc"]:
            day = results["capitals"][code][m["date"]]
            capital_days[code][m["date"]] = round(day - base["capitals"][code][m["date"]], 1)

    scores = [a for values in hosts.values() for a in values]
    above = sum(a > 0 for a in scores)
    # Rounded to 0.1 first, as on the page: Buenos Aires averages +0.04, shown as 0.0.
    capitals_above = sum(round(mean(list(days.values())), 1) > 0 for days in capital_days.values())
    averages = {code: signed(mean(values)) for code, values in hosts.items()}
    print(f"{above} of {len(scores)} matches above normal, average {signed(mean(scores))}")
    print("Host averages:", ", ".join(f"{code} {value}" for code, value in averages.items()))
    print(f"{capitals_above} of {len(capitals)} capitals above normal")

    typed = {
        "og:image:alt": re.search(r'property="og:image:alt" content="([^"]*)"', html),
        "twitter:image:alt": re.search(r'name="twitter:image:alt" content="([^"]*)"', html),
        "noscript": re.search(r"<noscript>(.*?)</noscript>", html, re.S),
    }
    for place, found in typed.items():
        if not found:
            problems.append(f"{place}: not found in index.html")
            continue
        text = found.group(1)
        for value in averages.values():
            if value not in text:
                problems.append(f"{place}: {value} is missing")
        if place == "noscript" and f"{above} of {len(scores)}" not in text:
            problems.append(f"{place}: {above} of {len(scores)} is missing")

    if problems:
        sys.exit("Out of step with the data:\n  " + "\n  ".join(problems))
    print("The typed numbers in index.html match the data.")


if __name__ == "__main__":
    main()
