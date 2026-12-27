# Santa aerodynamics

Would a compact grid of nine reindeer be easier to pull through the air than one leader followed by four pairs?

At **100 km/h**, the paired formation had **6.65% less mean drag** than the 3 × 3 grid in this simulation. The difference was about **120 N**, or **3.33 kW (4.5 hp)** of power to overcome aerodynamic drag. Both formations had the same projected frontal area on the computational grid.

**Follow-up · [Should Santa fly like geese?](#v-formation)** The V tested here produced **50.08% more drag** than the pairs. The V run took about **12 min 28 s** on a single **NVIDIA Quadro RTX 4000 (8 GB)** with **52,224,000 cells**.

**Follow-up · [Can a converging V cut drag?](#converging-v-follow-up)** Reversing the V gave a mean drag **0.14% lower** than the diverging V over the same time window. With one run per layout, this small difference is not evidence of a repeatable reduction.

**Latest case · [NACA 0018 wake-path formation](#naca-0018-wake-path-follow-up)** The fixed-body F layout averaged **1,738.343 N**: **31.20% less drag than B** and **31.10% less than E**, but **3.26% more than A pairs**. Its projected area is **2.9648 m²**, between A/D (**1.3584 m²**) and the V layouts (**4.0752 m²**). This is one run, so the block differences are descriptive.

[View the force histories](results/) · [Original summary](results/summary.txt) · [V summary](results/B/summary.txt) · [F summary](results/F/summary.txt) · [F layout](results/Santa_AirfoilWake_layout.webp) · [F wake slice](results/Santa_AirfoilWake_wake.webp) · [Inspect the solver setup](src/setup.cpp)

<img src="results/Santa_Wakes.png" alt="Top view of the two reindeer wakes at 5.184 seconds. Air flows from right to left. The paired formation averaged 1,683 N of drag and the compact grid averaged 1,803 N." width="660">

The image shows one instantaneous horizontal slice through the torsos. Yellow and orange indicate slower streamwise flow. Dark blue corresponds to the inlet speed. The white regions are sections through the stationary bodies. The drag values come from the total force on the three-dimensional geometry, averaged over time.

## V formation

In the follow-up we kept the leader, the other eight bodies and the 3 m spacing between rows. In A the followers stay 0.8 m either side of the centreline. In B each successive pair spreads another 0.8 m to each side, reaching ±3.2 m at the back.

<img src="results/Santa_V_Layouts.png" alt="Top views of nine reindeer. Behind one leader, A has two parallel files and B spreads into a V with a 6.4 m gap between the rear body centres." width="540">

At 100 km/h the mean drag rose from **1,683.49 N** in A to **2,526.54 N** in B. That is a difference of **843 N**, or **23.42 kW** of extra power to overcome aerodynamic drag at this speed. The percentage uses A as the reference, 100 × (B − A) / A. The three consecutive blocks gave increases of 50.00%, 49.78% and 50.46%.

The V produced just 1.50% more drag than nine times the isolated-body result. That is consistent with much less shelter from the wakes of the reindeer ahead. We have no uncertainty estimate to establish whether the 1.50% difference is meaningful.

This test covers **one V angle and spacing** with fixed bodies. The projected frontal area tripled from 1.3584 to 4.0752 m². The corresponding fraction of the tunnel cross-section rose from 1.30% to 3.90%. The V leaves 1.84 m to the nearest side boundary. A wider-domain study would help isolate boundary effects. These models have no lifting wings, so the comparison cannot test how birds exploit wingtip upwash.

**Run time.** The V case used a single NVIDIA Quadro RTX 4000 with 8 GB of VRAM. The 800 × 272 × 240 lattice contains 52,224,000 cells. Advancing 60,000 steps (5.184 s of simulated time) took approximately 12 min 28 s of wall time, including setup and field output. This estimate uses the original ZIP entry times for `B/case.txt` (17:14:44) and `B/complete.txt` (17:27:12). Video encoding followed separately.

## Converging V follow-up

This follow-up reverses the lateral progression of B while keeping the same nine fixed reindeer, 3 m row spacing, 40 mm grid, 100 km/h flow and 4.0752 m² projected area. Air flows right to left, so E starts wider upstream and narrows to one reindeer downstream.

E averaged **2,523.078 N**; the diverging B case averaged **2,526.543 N** over the same 334 samples from 2.30688 to 5.184 s. The difference is **−3.465 N (−0.137%)**. The three block differences are small and descriptive; there is one run per layout, so this does not establish a repeatable drag reduction. See the [E force history](results/E/history.csv) and [E summary](results/E/summary.txt).

<img src="results/Santa_ConvergingV_Layouts.png" alt="Plan-view layouts for paired A and downstream-converging E. Air flows from right to left." width="540">

[V launcher](Santa_V.py) · [V force history](results/B/history.csv) · [V parameters](results/B/meta.json) · [Converging-V launcher](Santa_ConvergingV.py) · [E force history](results/E/history.csv) · [E parameters](results/E/meta.json) · [FluidX3D by Dr. Moritz Lehmann](https://github.com/ProjectPhysX/FluidX3D)

## NACA 0018 wake-path follow-up

This case tests a comment proposing a streamlined, airfoil-like path for the nine bodies. The symmetric NACA 0018 thickness curve is only a plan-view placement envelope: the 12 m chord has a leader at the leading edge and four mirrored pairs at x/c = 0.15, 0.35, 0.60 and 0.80. The body centers are snapped to the 40 mm lattice. The reindeer remain separate, fixed body masks; there is no solid wing or airfoil surface and no lift model.

<img src="results/Santa_AirfoilWake_layout.webp" alt="Nine fixed reindeer arranged along a NACA 0018 plan-view envelope. Airflow is from right to left." width="660">

<img src="results/Santa_AirfoilWake_wake.webp" alt="Final saved axial-velocity slice for the NACA 0018 wake-path formation at 5.184 seconds. Air flows right to left." width="660">

At 100 km/h, F averaged **1,738.343 N** over 334 samples from 2.30688 to 5.184 s. This is **788.200 N (31.20%) below** the diverging V B and **784.735 N (31.10%) below** the converging V E. It is **54.855 N (3.26%) above** the paired A layout and **65.024 N (3.61%) below** grid D.

The projected areas are A/D 1.3584 m², F 2.9648 m² and B/E 4.0752 m². F therefore has about 2.18 times the paired layout's projected area but nearly the same total drag in this run. That is compatible with wake shielding and flow interaction, but one run per formation cannot establish the mechanism or a repeatable advantage. Three block means for F were 1,743.453, 1,738.216 and 1,733.316 N; adjacent samples are correlated, so these are descriptive.

The case used the same 800 × 272 × 240 grid, 40 mm spacing, 100 km/h inlet and 60,000 steps as B and E. The GPU solver took 691.5 s on one Quadro RTX 4000. Bodies were stationary; there was no sleigh, tow line or flapping. The NACA profile is a placement guide, not a continuous aerodynamic surface. The [force history](results/F/history.csv) and [case summary](results/F/summary.txt) are archived. The [video renderer](render_Santa_AirfoilWake_video.py) can encode all 600 saved slices from a local completed run; full velocity fields stay local.

[Launcher](Santa_AirfoilWake.py) · [Run notes](README_Santa_AirfoilWake.md) · [F parameters](results/F/meta.json) · [F force history](results/F/history.csv) · [UIUC NACA 0018 coordinates](https://m-selig.ae.illinois.edu/ads/coord_database.html)

## What was measured

| Configuration | Mean drag | Reduction relative to nine isolated animals |
| --- | ---: | ---: |
| One isolated reindeer | 276.59 N | — |
| Nine isolated reindeer, calculated as 9 × solo | 2,489.28 N | Reference |
| A · One leader followed by four pairs | 1,683.49 N | 32.37% |
| D · Three rows of three | 1,803.37 N | 27.55% |
| B · One leader with two diverging files | 2,526.54 N | −1.50% |
| E · Four pairs narrowing to one downstream | 2,523.08 N | −1.36% |
| F · NACA 0018 wake-path envelope | 1,738.34 N | 30.17% |

The original A and D simulations used 3 m longitudinal spacing and 1.6 m between neighbours in each row. Each had a projected area of 1.3584 m² after voxelization. B and E both have 4.0752 m² projected area. E uses 3 m longitudinal spacing and 0.8 m lateral steps per arm, narrowing from two reindeer upstream to one downstream. F has 2.9648 m² projected area and uses NACA 0018 profile stations for its plan-view body centers; its locations are generated by the [F launcher](Santa_AirfoilWake.py), not stored in [geometry/placements.csv](geometry/placements.csv). C (single file) remains untested.

We discarded two flow-through times (2.304 s) and averaged the remaining 334 samples, from 2.30688 to 5.184 s. For the original A and D comparison, the percentage advantage is 100 × (D − A) / D. Across three consecutive blocks it was 6.41%, 6.39% and 7.14%. B, E and F use this same averaging window: B averaged 2,526.543 N and E 2,523.078 N, a nominal E − B difference of −3.465 N (−0.137%). The three block differences are small and descriptive; there is one run per V layout, so this does not establish a repeatable drag reduction. Adjacent samples are correlated.

**Limits.** This educational comparison uses fixed poses, a coarse grid and prescribed equilibrium conditions on all six outer faces. Antlers, legs, boundary layers and wake interactions have limited resolution. Grid and domain independence remain untested. There is no sleigh, tow line, propulsion model or moving limb. Total drag cannot tell us which reindeer works hardest.

## Check the results without a GPU

From the repository root, run the following with Python 3.9 or newer. It reads all six archived force histories and uses only the Python standard library.

```bash
python3 verify.py
```

The [results directory](results/) includes each case's parameters, completion marker and full force history. A, D and solo include final wake images; B and E include layout diagrams; F includes the NACA layout and final wake slice. The full velocity fields stay in the local run folders. The launcher uses the published A mean rounded to 0.001 N. The verifier uses the full history, so the final decimal place of the force difference can vary. The CSV records total drag in newtons, two transverse force components, the peak absolute axial velocity ratio on the saved slice and the mean lattice density on that slice.

## Reproduce the runs on Linux

The published runs used a Quadro RTX 4000. You need a working OpenCL runtime and device driver, a C++17 compiler, the OpenCL loader, Python 3 and its venv module. The OpenCL headers are included. Allow around 3 GB for local run output. The main solver arrays use about 3.5 GB of device memory, including one allocation of about 1,893 MiB. Leave additional memory for the driver and display.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
bash build.sh
python3 run.py smoke
# Original cases A, D and solo
python3 Santa_Retry.py --device 0
# Follow-up B only
python3 Santa_V.py --device 0
# Follow-up E only: downstream-converging V
python3 Santa_ConvergingV.py --device 0
# NACA 0018 wake-path formation F
python3 Santa_AirfoilWake.py --device 0
```

Select the OpenCL device ID printed by the smoke test if it differs from 0. The smoke test checks hardware only. **Santa_Retry.py** runs A, D and solo sequentially in the original domain and saves a new batch under `runs/`. The shorter presets in `run.py` were used for exploratory work. The optional compact fallback changes the domain and was not used here.

**Santa_V.py** runs B independently with the same grid, time step and sampling window. You can skip Santa_Retry.py to run B alone. Use `python3 Santa_V.py --prepare-only` to check the V inputs and draw the layouts without a GPU. The launcher compares B against the published A mean. It renders a synchronized A wake only if it finds the original A history and matching local fields. Otherwise the A panel shows a labelled layout. The full velocity fields stay local.

**Santa_ConvergingV.py** runs E with a mirrored V that narrows downstream. It uses a temporary placement table, leaving `geometry/placements.csv` unchanged. The launcher's own summary compares E with A; `verify.py` compares E directly with B over the same saved time window.

**Santa_AirfoilWake.py** runs F with centers sampled from the NACA 0018 plan-view thickness curve. It writes the F voxel mask directly, leaving `geometry/placements.csv` and the solver source unchanged. Use `python3 Santa_AirfoilWake.py --prepare-only` to validate the geometry without starting OpenCL. The [video renderer](render_Santa_AirfoilWake_video.py) encodes all 600 saved F slices; run `python3 render_Santa_AirfoilWake_video.py runs/YOUR_AIRFOIL_DIRECTORY/F` from the repository root.

To compare a fresh B run with the archived A, D and solo force histories, replace YOUR_V_DIRECTORY with the folder printed by Santa_V.py. For a new baseline, replace `results` with the corresponding Santa_Retry.py output folder.

```bash
python3 verify.py results --vee runs/YOUR_V_DIRECTORY
```

To compare a fresh E run with archived B, replace YOUR_CONVERGING_V_DIRECTORY with the folder printed by Santa_ConvergingV.py.

```bash
python3 verify.py results --converging runs/YOUR_CONVERGING_V_DIRECTORY
```

To prepare E without running the solver, use `python3 Santa_ConvergingV.py --prepare-only`. To prepare the original A, D and solo inputs, use `python3 Santa_Retry.py --prepare-only`. Each mask comes from the included 40 mm voxel list. The optional `masks.py` script rebuilds the lists from the posed STL if VTK is installed. The STL coordinates are in metres.

To compare a fresh F run with archived A, D, B and E, replace YOUR_AIRFOIL_DIRECTORY with the folder printed by Santa_AirfoilWake.py (the folder containing `F/`).

```bash
python3 verify.py results --airfoil runs/YOUR_AIRFOIL_DIRECTORY
```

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
