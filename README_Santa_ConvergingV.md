# Santa converging-V GPU run

This companion run tests the mirrored form of the previous downstream-diverging V. Air moves toward `-X`. The new layout has two reindeer at the upstream end and narrows row by row to one reindeer at the downstream end.

The comparison keeps the existing setup: nine fixed reindeer, 3 m between rows, 0.8 m lateral steps, 40 mm grid, 100 km/h inlet speed, and the same 800 × 272 × 240 domain. The existing FluidX3D solver is not changed. The case is called `E` in its output so the A/B/D archived cases stay intact.

## Install

1. Use the existing `santa-aerodynamics` repository checkout. Extract this ZIP into its root, beside `run.py` and `README.md`. It adds `Santa_ConvergingV.py`; it does not replace the repository's placement file or solver sources.
2. From that repository root, create or activate the project environment and build the solver if needed:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
bash build.sh
python3 run.py smoke
```

The smoke run prints available OpenCL devices. Use the Quadro RTX 4000's device index below if it is not `0`. If the solver or OpenCL environment is already built in your checkout, you can skip the setup commands you have already completed.

## Check the geometry, then run

```bash
python3 Santa_ConvergingV.py --prepare-only
python3 Santa_ConvergingV.py --device 0
```

The full case uses the same 52.224 million-cell grid and 60,000-step duration as the prior V case. It should be similar in runtime and memory use to that run; the earlier V case took about 12 minutes 28 seconds on the Quadro RTX 4000. Keep around 3 GB free for output files. The script writes a timestamped directory under `runs/`, plus a force summary, comparison image/movie, and a compact result ZIP.

If the run stops, check `wind.log` inside the generated `E/` folder. The script compares the result with the published A-pairs mean; it can also use a local completed A run for a synchronized wake comparison if one is available.

## Compare with the diverging V

The run summary and comparison movie use the paired A layout as their archived reference. To compare the new E history directly with the existing diverging B history over the same averaging window, run this from the repository root after E completes:

```bash
python3 verify.py results --converging runs/Santa_ConvergingV_YYYYMMDD_HHMMSS
```

Replace the folder with the timestamped path printed by the launcher. The verifier reports E − B and the percentage difference for the full window and each descriptive block.

## What the comparison can establish

It tests one reversed V layout with fixed poses. It does not by itself establish an optimal formation or model how birds use wingtip upwash. Check projected area and tunnel-boundary effects when interpreting the drag difference. The placement data for the new case are written to a temporary directory during preparation; the repository's existing `geometry/placements.csv` is left untouched.

The solver and its use remain subject to the repository's `LICENSE.md` and the upstream FluidX3D license.
