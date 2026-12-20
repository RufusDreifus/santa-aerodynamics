"""Recalculate the comparison for the original 800 x 272 x 240 runs. Standard library only."""
import csv
import json
import math
import sys
from pathlib import Path
from statistics import mean

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "results"
speed = 100 / 3.6
drag = {}
for case in ("A", "D", "solo"):
    folder = root / case
    meta = json.loads((folder / "meta.json").read_text())
    expected = dict(case=case, nx=800, ny=272, nz=240, rate=25, lead=650, z0=114,
                    bodies=1 if case == "solo" else 9, steps=60000, stride=100,
                    U_m_s=speed, dx_m=0.04, dt_s=0.0000864)
    if any(meta[k] != v for k, v in expected.items()):
        raise ValueError(f"{case} has different run settings")
    if int((folder / "complete.txt").read_text()) != meta["steps"]:
        raise ValueError(f"{case} is incomplete")
    with (folder / "history.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    steps = [int(r["step"]) for r in rows]
    if steps != list(range(100, 60001, 100)):
        raise ValueError(f"{case} is missing force samples")
    drag[case] = []
    for row, step in zip(rows, steps):
        if not all(math.isfinite(float(x)) for x in row.values()):
            raise ValueError(f"{case} has non-finite values")
        if abs(float(row["t_s"]) - step * meta["dt_s"]) > 1e-6:
            raise ValueError(f"{case} has inconsistent sample times")
        if step * 0.06 >= 2 * meta["nx"]:
            drag[case].append(float(row["drag_N"]))

print("Mean drag in N after two flow-throughs. Positive advantage means lower drag for A.")
print("window     n         A         D      solo   A advantage   gap (kW)   A vs 9 solo   D vs 9 solo")
# First block receives the extra sample so the blocks match numpy.array_split.
for label, interval in [("overall", slice(None)), ("block 1", slice(0,112)),
                        ("block 2", slice(112,223)), ("block 3", slice(223,None))]:
    a, d, solo = [mean(drag[k][interval]) for k in ("A", "D", "solo")]
    n = len(drag["A"][interval])
    print(f"{label:8} {n:3} {a:9.3f} {d:9.3f} {solo:9.3f} {1-a/d:12.4%}"
          f" {(d-a)*speed/1000:10.4f} {1-a/(9*solo):13.4%} {1-d/(9*solo):13.4%}")
