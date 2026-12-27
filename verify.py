"""Recompute the drag comparisons from the archived CSVs or local runs."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("batch", nargs="?", type=Path, help="folder containing archived cases")
parser.add_argument("--vee", type=Path, help="separate Santa_V_* run folder containing B")
parser.add_argument("--converging", type=Path, help="separate Santa_ConvergingV_* run folder containing E")
parser.add_argument("--airfoil", type=Path, help="separate Santa_AirfoilWake_* run folder containing F")
args = parser.parse_args()
root = args.batch or Path(__file__).resolve().parent / "results"
vee = (args.vee or root) / "B"
converging = (args.converging or root) / "E"
airfoil = (args.airfoil or root) / "F"
folders = {case: root / case for case in ("A", "D", "solo")}
# The default archive must include B. Original local batches only have A, D and solo.
if args.vee or not args.batch or vee.exists():
    folders["B"] = vee
if args.converging or not args.batch or converging.exists():
    folders["E"] = converging
if args.airfoil or not args.batch or airfoil.exists():
    folders["F"] = airfoil
areas = {"A": 1.3584, "D": 1.3584, "solo": 0.4528, "B": 4.0752, "E": 4.0752, "F": 2.9648}
speed = 100 / 3.6
drag = {}
for case, folder in folders.items():
    meta = json.loads((folder / "meta.json").read_text())
    expected = dict(case=case, layout=case, area_m2=areas[case],
                    nx=800, ny=272, nz=240, rate=25, lead=650, z0=114,
                    bodies=1 if case == "solo" else 9, steps=60000, stride=100,
                    U_m_s=speed, dx_m=0.04, dt_s=0.0000864)
    if any(meta.get(k) != v for k, v in expected.items()):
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
windows = [("overall", slice(None)), ("block 1", slice(0, 112)),
           ("block 2", slice(112, 223)), ("block 3", slice(223, None))]
for label, interval in windows:
    a, d, solo = [mean(drag[k][interval]) for k in ("A", "D", "solo")]
    n = len(drag["A"][interval])
    print(f"{label:8} {n:3} {a:9.3f} {d:9.3f} {solo:9.3f} {1-a/d:12.4%}"
          f" {(d-a)*speed/1000:10.4f} {1-a/(9*solo):13.4%} {1-d/(9*solo):13.4%}")

if "B" in drag:
    print("\nV formation. Positive differences mean higher drag for B.")
    print("window     n       B (N)   B - A (N)     B vs A    gap (kW)    9 solo (N)   B vs 9 solo")
    for label, interval in windows:
        a, b, solo = [mean(drag[k][interval]) for k in ("A", "B", "solo")]
        n = len(drag["B"][interval])
        print(f"{label:8} {n:3} {b:11.3f} {b-a:11.3f} {b/a-1:10.4%}"
              f" {(b-a)*speed/1000:11.4f} {9*solo:13.3f} {b/(9*solo)-1:13.4%}")

if "E" in drag:
    reference = "B" if "B" in drag else "A"
    print(f"\nConverging V formation. Positive E - {reference} means higher drag for E.")
    print(f"window     n       E (N) {reference:>9} (N)   E - {reference} (N)   E vs {reference}")
    for label, interval in windows:
        e = mean(drag["E"][interval])
        ref = mean(drag[reference][interval])
        n = len(drag["E"][interval])
        print(f"{label:8} {n:3} {e:11.3f} {ref:11.3f} {e-ref:16.3f} {e/ref-1:11.4%}")


if "F" in drag:
    references = [case for case in ("A", "D", "B", "E") if case in drag]
    print("\nNACA 0018 wake-path formation. Positive F - reference means higher drag for F.")
    print("window     n      F (N)   reference     ref (N)    F - ref (N)    F vs ref")
    for label, interval in windows:
        f = mean(drag["F"][interval])
        n = len(drag["F"][interval])
        for reference in references:
            ref = mean(drag[reference][interval])
            print(f"{label:8} {n:3} {f:9.3f} {reference:>9} {ref:11.3f}"
                  f" {f-ref:13.3f} {f/ref-1:10.4%}")
