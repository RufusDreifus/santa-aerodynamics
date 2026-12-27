# NACA 0018 wake-path formation (case F)

This launcher adds case F to the existing FluidX3D checkout and solver. Run it from the repository root. It does not edit `geometry/placements.csv` or the solver source.

## Geometry

The plan-view envelope is based on the symmetric NACA 0018 airfoil listed in the [UIUC Airfoil Data Site](https://m-selig.ae.illinois.edu/ads/coord_database.html). The chord is 12 m. With the project airflow moving right to left, the leading edge is at `x = 0` and the downstream direction is negative X.

One reindeer is at the leading edge. Four upper/lower pairs are placed on the airfoil thickness curve at `x/c = 0.15, 0.35, 0.60, 0.80`, then snapped to the solver's 40 mm cell-face lattice. This is a reproducible first-pass interpretation of the comment sketch, not a pixel-by-pixel reconstruction. The reindeer remain separate bodies; the profile is a placement envelope, not a solid airfoil.

With the project’s 40 mm body mask, the arrangement has no body overlaps, a projected area of 2.9648 m², and a body-envelope width of about 2.92 m. The previous B and E V cases span about 7.2 m including the bodies.

## Run on the GPU

1. Change to the root of your existing `santa-aerodynamics` checkout, beside `run.py`:

   ```bash
   cd /path/to/santa-aerodynamics
   ```

2. Activate the project environment. For an existing setup:

   ```bash
   source .venv/bin/activate
   ```

   For a new setup, run these once from the repository root:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python3 -m pip install -r requirements.txt
   bash build.sh
   ```

3. Check the geometry and see the OpenCL device number:

   ```bash
   python3 Santa_AirfoilWake.py --prepare-only
   python3 run.py smoke
   ```

4. Run F on the Quadro RTX 4000, using the device index printed by the smoke run:

   ```bash
   python3 Santa_AirfoilWake.py --device 0
   ```

The run uses the same 800 × 272 × 240 grid, 40 mm resolution, 100 km/h inlet and 60,000-step duration as the existing cases. Keep at least 3 GB free for saved velocity fields and outputs. The solver uses OpenCL.

The script creates a timestamped folder under `runs/` containing `F/`, `summary.txt`, a plan-view layout, a final wake-slice image, and `Santa_AirfoilWake_results.zip`. The summary compares F with the archived A, B, D and E mean drags over the same averaging window. It also reports the F projected area and maximum body-envelope width.

The script checks that it is running against the expected Santa solver files, validates the voxelized F geometry, and writes the same `solid.u32`, `case.txt`, and `meta.json` inputs that `run.py` normally prepares. It does not pass F through the general placement-table parser, and it does not modify the repository's `geometry/placements.csv`. If the solver stops, inspect `F/wind.log` in the timestamped run folder.

## Profile source

The NACA 0018 profile is from the [UIUC Airfoil Coordinates Database](https://m-selig.ae.illinois.edu/ads/coord_database.html), entry `naca0018.dat`. This case samples its symmetric thickness curve for body-center locations. The formation test does not model a continuous wing surface or wingtip lift.
