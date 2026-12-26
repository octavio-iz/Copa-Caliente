# The Copa Caliente / La Copa Caliente

The 2026 FIFA World Cup (June 11 – July 19, 2026), scored by heat. A bilingual (English and Spanish) dashboard that rates all 104 matches by how much hotter the host city's gameday high was than its own 1961–1990 normal, then ranks the three host nations (USA, Mexico and Canada, 16 host cities) by their average per match. A cup nobody wants to win.

[![The Copa Caliente as a poster: 104 black bars, one per match, rise and fall from the normal line on a blue-to-red ground](docs/screenshot.jpg)](https://octavio-iz.github.io/Copa-Caliente/)

This is the final record of the tournament. The numbers change only when an error is corrected.

**Corrected December 22, 2026.** Two errors, both fixed:

1. Matches 6, 20 and 36 are late kickoffs that had been filed a day early.
2. The 1961–1990 normals came from ERA5-Land, a finer dataset, while the 2026 temperatures came from ERA5. The two can differ by several degrees near water: in Toronto the old normals were about 3.7°C too low for a fair comparison. Both sides now use ERA5.

Together they moved the count of matches above normal from 67 to 60, Canada from +3.3 to +1.5°C, Mexico from +1.7 to +0.6, the USA from +0.9 to +0.5, and the count of capitals above normal from 40 to 42 of 48. The three hosts' likely ranges now overlap, so their order could be chance.

Page: https://octavio-iz.github.io/Copa-Caliente/

## Past versions

The pictures were taken from each version's own code on December 26, 2026.

| Version 1 | Version 2 |
| --- | --- |
| ![Version 1: a white dashboard with a map of host cities and a table ranking the three hosts](docs/versions/v1.jpg) | ![Version 2: a white dashboard led by the finding and a thin strip of 104 colored squares](docs/versions/v2.jpg) |
| June 2026. A live tracker with a map, a league table and a news feed. Shown with the final temperatures loaded; its scores predate the December corrections. [Code](https://github.com/octavio-iz/Copa-Caliente/tree/738e156) | Live from December 22 to 26, 2026. The final record: finding first, a strip of squares, corrected data. [Code](https://github.com/octavio-iz/Copa-Caliente/tree/6909b2d) |

### What changed in version 3

- **One picture first:** the 104 matches fill the first screen as bars. They were a strip about 45 pixels tall.
- **The ground is the scale:** its color at each height is that many degrees from normal.
- **Fair colors:** hot and cold use matching steps. The strongest blue used to start at −1.5°C but the strongest red only at +3.5°C.
- **No podium:** the three hosts share one scale with every match shown, because their order could be chance.
- **Careful words:** "hottest city" became "furthest above its own normal", and the headline says the days were hotter, not the matches.
- **For the press:** a sentence to copy, the chart and the data are on the front page.
- **Tabs:** Matches, Back home, Data, Reading list and About. The other charts from version 2 are in Data. The last-five form chips are gone.

## Files

- `index.html`: the whole dashboard. No build step.
- `vendor/`: D3, TopoJSON, the country outlines and the fonts (Alfa Slab One, Anton, Archivo Narrow), with their licenses. The page loads nothing from other sites unless `results.json` is missing.
- `results.json`: the final gameday temperatures, from the ERA5 archive. Made by `scripts/build_results.py`.
- `baselines.json`: each host city's and capital's 1961–1990 normal for every tournament date (ERA5, ±7-day window), plus the pre-season numbers. Made by `scripts/build_baselines.py`.
- `news.json`: the reading list, from before the opening match to two weeks after the final (Aug 2, 2026). Items may carry a one-line `summary` and `summary_es`.
- `copa-caliente-card.png`: the link-preview image.
- `share/`: the chart in English and Spanish, for the page's download button.
- `docs/`: the pictures in this README.
- `scripts/build_results.py`: pulls the final temperatures and writes `results.json`.
- `.github/workflows/build-results.yml`: runs the script on GitHub and commits `results.json`.
- `scripts/build_baselines.py`: downloads the 1961–1990 daily highs again, works out the normals and lists any difference from `baselines.json`. Its header explains how to run it (about two and a half hours, because the free weather service limits the speed).
- `scripts/check_numbers.py`: works out the main numbers again from the data files and checks the places where they are typed by hand.

## Rebuilding results.json

Either run it on GitHub (Actions tab, "Build results.json", Run workflow) or on your computer:

```
python3 scripts/build_results.py
```

It needs Python 3.8 or newer and an internet connection, nothing else. If `results.json` is missing, the page asks the same ERA5 archive from the visitor's browser and offers a "Save results.json" button in the footer.

## Where every number comes from

| On the page | How it's worked out | Source |
|---|---|---|
| Match score (anomaly) | gameday high minus that city's normal for that date | `results.json` → `matches[id].tmax`, minus `baselines.json` → `cities[city][date]` |
| Host nation score, winner of the cup | average of its matches' scores | same as above, matches in that nation's cities |
| Played count, city averages | counts and averages of match scores | same |
| "60 hotter, 43 cooler, 1 at normal" | counts of scores above, below and at 0 | same |
| City furthest above its own normal | city with the highest average match score | same |
| Golden Heat award | single highest match score | same |
| Tournament trend | every match score, and the running average per nation | same |
| "Likely average" under each host's dots | middle 95% of 10,000 averages, each made by redrawing whole five-day blocks of the schedule at random (fixed seed) | same |
| Two kinds of heat | match score against feels-like high, with city averages | the score, and `results.json` → `matches[id].feels_max` |
| Top 10 matches: High, vs normal, Feels like | top 10 by score, temperature or feels-like | `tmax`, the score, and `results.json` → `matches[id].feels_max` |
| Capital scores (fixtures and World Table) | capital's high on that matchday minus its normal | `results.json` → `capitals[code][date]`, minus `baselines.json` → `capitals[code][date]` |
| "X of 48 capitals above normal" | count of nations whose average capital score, rounded to 0.1°C as shown, is above 0 | same |
| Pre-season form, "since USA '94 / México '86" | June–July average of the host cities: 1991–2020 minus 1961–1990; and 2016–2025 minus the ten years up to that World Cup (the original builder's recent years weren't recorded; 2016–2025 was chosen in December 2026) | `baselines.json` → `preseason`, `since` |
| City card normal | average of the city's normals over the tournament | `baselines.json` → `cities[city]` |
| 39 days, 34 matchdays | June 11 to July 19; five of those days had no match | fixed dates |
| Knockout teams and the final result | as published by FIFA | FIFA, "World Cup 2026 Knockout Stages: All the results up to the final" |

## Method and limits

- Gameday highs and normals both come from the ERA5 reanalysis (ECMWF / Copernicus) through Open-Meteo, so the comparison is like for like.
- This is city heat, not pitch heat: one reading per city from a grid about 25–30 km wide. Atlanta, Dallas and Houston play in air-conditioned stadiums, and Vancouver's roof stayed closed. The page has a switch to leave out the air-conditioned ones.
- The score uses air temperature only. "Feels like" is Open-Meteo's apparent temperature, shown for context. It is not a wet-bulb globe temperature (WBGT).
- Each capital is sampled only on its team's matchdays, three to eight days, so any single World Table rank is mostly weather.

Data: Open-Meteo (CC BY 4.0), ERA5 by ECMWF / Copernicus. Made by Octavio Izaurralde.
