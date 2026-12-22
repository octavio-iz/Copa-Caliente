"""2026 gameday highs from ERA5-Land, the source behind the normals in baselines.json."""
import json, sys
sys.path.insert(0, "scripts")
import build_results as b
b.MODEL = "era5_land"
b.OUT = b.ROOT / "source-test" / "results-land.json"
b.main()
