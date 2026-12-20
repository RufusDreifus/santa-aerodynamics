# Santa aerodynamics

Would a compact grid of nine reindeer be easier to pull through the air than one leader followed by four pairs?

At **100 km/h**, the paired formation had **6.65% less mean drag** than the 3 × 3 grid in this simulation. The difference was about **120 N**, or **3.33 kW (4.5 hp)** of power to overcome aerodynamic drag. Both formations had the same projected frontal area on the computational grid.

[View the force histories](results/) · [Read the numerical summary](results/summary.txt) · [Inspect the solver setup](src/setup.cpp)

<img src="results/Santa_Wakes.png" alt="Top view of the two reindeer wakes at 5.184 seconds. Air flows from right to left. The paired formation averaged 1,683 N of drag and the compact grid averaged 1,803 N." width="660">

The image shows one instantaneous horizontal slice through the torsos. Yellow and orange indicate slower streamwise flow. Dark blue corresponds to the inlet speed. The white regions are sections through the stationary bodies. The drag values come from the total force on the three-dimensional geometry, averaged over time.

## What was measured

| Configuration | Mean drag | Reduction relative to nine isolated animals |
| --- | ---: | ---: |
| One isolated reindeer | 276.59 N | — |
| Nine isolated reindeer, calculated as 9 × solo | 2,489.28 N | Reference |
| A · One leader followed by four pairs | 1,683.49 N | 32.37% |
| D · Three rows of three | 1,803.37 N | 27.55% |

The two team simulations used 3 m longitudinal spacing and 1.6 m between neighbours in each row. Each had a projected area of 1.3584 m² after voxelization. The letters match the [layout file](geometry/placements.csv). B and C are untested concepts.

We discarded two flow-through times (2.304 s) and averaged the remaining 334 samples, from 2.30688 to 5.184 s. The percentage advantage is 100 × (D − A) / D. Across three consecutive blocks it was 6.41%, 6.39% and 7.14%. Adjacent samples are correlated. These blocks show variation within one run per configuration.

**Limits.** This educational comparison uses fixed poses, a coarse grid and prescribed equilibrium conditions on all six outer faces. Antlers, legs, boundary layers and wake interactions have limited resolution. Grid and domain independence remain untested. There is no sleigh, tow line, propulsion model or moving limb. Total drag cannot tell us which reindeer works hardest.

## Check the results without a GPU

From the repository root, run the following with Python 3.9 or newer. It reads the three archived force histories and uses only the Python standard library.

```bash
python3 verify.py
```

The [results directory](results/) includes each case's parameters, completion marker, full force history and final wake image. The CSV records total drag in newtons, two transverse force components, the peak absolute axial velocity ratio on the saved slice and the mean lattice density on that slice.

## Reproduce the runs on Linux

The published runs used a Quadro RTX 4000. You need a working OpenCL runtime and device driver, a C++17 compiler, the OpenCL loader, Python 3 and its venv module. The OpenCL headers are included. Allow around 2 GB for local run output. The main solver arrays use about 3.5 GB of device memory, including one allocation of about 1,893 MiB. Leave additional memory for the driver and display.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
bash build.sh
python3 run.py smoke
python3 Santa_Retry.py --device 0
```

Select the OpenCL device ID printed by the smoke test if it differs from 0. The smoke test checks hardware only. **Use Santa_Retry.py for the published cases.** It sets all three domains to the same dimensions, runs A, D and solo sequentially and saves a new batch under `runs/`. The shorter presets in `run.py` were used for exploratory work. The optional compact fallback changes the domain and was not used here.

To prepare the inputs without running the solver, use `python3 Santa_Retry.py --prepare-only`. Each mask comes from the included 40 mm voxel list. The optional `masks.py` script rebuilds the lists from the posed STL if VTK is installed. The STL coordinates are in metres.

To recreate the still from the archived snapshots, run the following after installing the Python dependencies.

```bash
python3 Santa_Wakes.py results --still
```

To check a fresh batch and render its synchronized MP4, replace YOUR_BATCH_DIRECTORY with the directory printed by the launcher.

```bash
python3 verify.py runs/YOUR_BATCH_DIRECTORY
python3 Santa_Wakes.py runs/YOUR_BATCH_DIRECTORY
```

The movie uses 334 saved frames at 24 fps. The raw velocity slices and solid indices stay in the local run directories. The smaller results ZIP contains the force histories and stills.

## Numerical setup

| Parameter | Value |
| --- | --- |
| Solver | FluidX3D 3.9, D3Q19, SRT, FP32/FP16S, Smagorinsky–Lilly subgrid model |
| Mesh | 800 × 272 × 240, 52,224,000 cells |
| Domain | 32 × 10.88 × 9.60 m |
| Cell size | 0.04 m |
| Density and kinematic viscosity | 1.34 kg/m³ and 1.25 × 10⁻⁵ m²/s |
| Inlet velocity | 27.778 m/s toward −X, lattice speed 0.06 |
| Duration | 60,000 steps of 86.4 μs, one sample every 100 steps |
| Drag | Negative X component of total momentum-exchange force |
| Slice | 20 mm above the torso reference point |

## Credits and licence

This is an **altered version** of [FluidX3D 3.9 by Dr. Moritz Lehmann](https://github.com/ProjectPhysX/FluidX3D/tree/abdc306b573c0869f638def4075667cec3826bd5), prepared for public education. The changes are in [src/setup.cpp](src/setup.cpp) and [src/defines.hpp](src/defines.hpp). They configure the wind tunnel, body masks, force measurement and slice output. The simulation kernel is unchanged.

The original [FluidX3D licence](LICENSE.md) applies to the solver. Please read its use and publication restrictions before redistributing or reusing the code. For scientific publications see the [upstream references](https://github.com/ProjectPhysX/FluidX3D#references).

The posed geometry and render are based on Mint's [Christmas Reindeer](https://mint.gg/free-3d-models/christmas-reindeer), released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Font licences are included in [fonts](fonts/). The OpenCL headers retain their [licence](src/OpenCL/LICENSE.txt).
