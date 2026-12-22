# The Copa Caliente

A bilingual (English and Spanish) dashboard that scores all 104 matches of the 2026 FIFA World Cup (June 11 – July 19, 2026) by heat. For each match, the host city's gameday high is compared with that city's own 1961–1990 normal (ERA5), and the anomalies are averaged across the 16 host cities in the USA, Mexico and Canada.

Live site: https://copacaliente.kiosco.us/

## What's here

- `index.html`: the whole dashboard in one file, with a D3 tournament trend chart.
- `baselines.json`: each host city's 1961–1990 normals.
- `news.json`: the newsfeed shown on the page.
- `copa-caliente-card.png`: the link-preview image.

Data: Open-Meteo and ERA5 reanalysis.
