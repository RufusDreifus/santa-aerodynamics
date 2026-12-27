#!/usr/bin/env python3
"""Run a compact NACA 0018 airfoil-path reindeer case in the Santa project.

Run from the santa-aerodynamics repository root:
  python3 Santa_AirfoilWake.py --prepare-only
  python3 Santa_AirfoilWake.py --device 0

The existing solver is used without edits. The F mask is written directly from
the validated, cell-snapped placement coordinates.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path.cwd()
NX, NY, NZ = 800, 272, 240
RATE, LEAD, Z0, STEPS, STRIDE = 25, 650, 114, 60000, 100
U = 100 / 3.6
DT = 0.06 / (RATE * U)
CHORD_M = 12.0
THICKNESS_RATIO = 0.18
STATIONS = (0.15, 0.35, 0.60, 0.80)
BODY_COUNT = 9
EXPECTED_AREA = 2.9648
BASE_A, BASE_B, BASE_D, BASE_E = 1683.488, 2526.543, 1803.367, 2523.078
INK, GREEN, RED, PAPER, NIGHT = '#102d34', '#00655c', '#a53c24', '#faf7ef', '#0e2635'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def half_thickness(xc):
    """NACA 4-digit thickness distribution, normalized by chord."""
    return 5 * THICKNESS_RATIO * (
        0.2969 * math.sqrt(xc) - 0.1260 * xc - 0.3516 * xc**2
        + 0.2843 * xc**3 - 0.1015 * xc**4
    )


def formation_points():
    # Airflow is toward -X. The leading edge is at x=0; pairs sit on the
    # upper/lower NACA 0018 profile at four chord stations. Snap the profile
    # samples to the solver's 40 mm cell-face lattice before preparing masks.
    points = [(0.0, 0.0)]
    for xc in STATIONS:
        x = round(-CHORD_M * xc * RATE) / RATE
        y = round(CHORD_M * half_thickness(xc) * RATE) / RATE
        points.extend([(x, -y), (x, y)])
    return points


F_POINTS = formation_points()


def read_layout():
    global RINGS, BODY
    require((ROOT / 'run.py').is_file() and (ROOT / 'geometry/body25.csv').is_file(),
            'Run from the santa-aerodynamics repository root, beside run.py and geometry/.')
    for name, expected in [
        ('geometry/body25.csv', '4cac17bb4fcb025651fbd4e1023d2be474db1fef3485bd219695dae2dc22f83f'),
        ('src/setup.cpp', 'e06b7f7cc4e38e1ada541550205c9ee9e17bfbbcbed4f09b433de8291bff2ebc'),
        ('src/defines.hpp', '42617634cb2588fcce3a6ae099c089dcae1519e26c6b76fc6f96ee0ad5ce6035'),
    ]:
        require(digest(ROOT / name) == expected,
                'Unexpected ' + name + '. Use the Santa solver files from the project repository.')
    BODY = np.loadtxt(ROOT / 'geometry/body25.csv', dtype=np.int64, delimiter=',')
    RINGS = json.loads((ROOT / 'geometry/outline.json').read_text())
    with (ROOT / 'geometry/placements.csv').open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    for tag, expected_points in [
        ('A_Pairs', [(0, 0)] + [(-3 * j, s * 0.8) for j in range(1, 5) for s in (-1, 1)]),
        ('B_Vee', [(0, 0)] + [(-3 * j, s * 0.8 * j) for j in range(1, 5) for s in (-1, 1)]),
    ]:
        got = [tuple(float(row[key + '_m']) for key in 'xy') for row in rows if row['case'] == tag]
        require(len(got) == 9 and np.allclose(sorted(got), sorted(expected_points)),
                'Unexpected ' + tag + ' positions in geometry/placements.csv.')


def solid_indices(points):
    offsets = np.array([(LEAD + round(x * RATE), NY // 2 + round(y * RATE), Z0)
                        for x, y in points], dtype=np.int64)
    xyz = (BODY[None, :, :] + offsets[:, None, :]).reshape(-1, 3)
    x, y, z = xyz.T
    require((x > 0).all() and (x < NX - 1).all() and (y > 0).all()
            and (y < NY - 1).all() and (z > 0).all() and (z < NZ - 1).all(),
            'Airfoil formation falls outside the tunnel domain.')
    ids = (x + NX * (y + NY * z)).astype('<u4')
    require(len(ids) == len(np.unique(ids)) == BODY_COUNT * len(BODY),
            'Airfoil formation contains overlapping reindeer masks.')
    area = len(np.unique(y + NY * z)) / RATE**2
    require(abs(area - EXPECTED_AREA) < 1e-6, 'Unexpected projected area for F.')
    body_min_y, body_max_y = float(BODY[:, 1].min()) / RATE, float(BODY[:, 1].max()) / RATE
    center_min_y, center_max_y = min(y for _, y in points), max(y for _, y in points)
    span = center_max_y + body_max_y - center_min_y - body_min_y
    return ids, area, span


def layout_preview(out):
    width, height = 1200, 620
    image = Image.new('RGB', (width, height), PAPER)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(ROOT / 'fonts/ibm-plex-sans/IBMPlexSans_700Bold.ttf'), 30)
    regular = ImageFont.truetype(str(ROOT / 'fonts/ibm-plex-sans/IBMPlexSans_400Regular.ttf'), 22)
    mono = ImageFont.truetype(str(ROOT / 'fonts/dm-mono/DMMono_400Regular.ttf'), 20)
    draw.text((40, 32), 'F  /  NACA 0018 WAKE-PATH FORMATION', font=font, fill=GREEN)
    draw.text((1160, 39), '9 reindeer  ·  12 m chord', font=mono, fill=INK, anchor='ra')
    draw.text((42, 84), 'NACA 0018 profile in plan view; body centers sampled on both surfaces',
              font=regular, fill='#526366')
    scale, left, cy = 78.0, 72.0, 332.0

    def xy(x, y):
        return (left + (x + 12.5) * scale, cy - y * scale)

    xs = np.linspace(0.0, 1.0, 201)
    upper = [xy(-CHORD_M * float(x), CHORD_M * half_thickness(float(x))) for x in xs]
    lower = [xy(-CHORD_M * float(x), -CHORD_M * half_thickness(float(x))) for x in xs[::-1]]
    profile = upper + lower
    draw.polygon(profile, fill='#dcece8', outline=GREEN, width=3)
    # Chord reference and profile-surface markers.
    draw.line([xy(0, 0), xy(-CHORD_M, 0)], fill='#95aaa4', width=2)
    for index, (x, y) in enumerate(F_POINTS, 1):
        for ring in RINGS:
            outline = [xy(x + float(a), y + float(b)) for a, b in ring]
            draw.polygon(outline, fill='#fffdf3', outline=INK)
        px, py = xy(x, y)
        draw.ellipse((px - 4, py - 4, px + 4, py + 4), fill=RED)
        draw.text((px + 8, py - 18), f'R{index:02d}', font=mono, fill=INK)

    draw.line((1110, 536, 150, 536), fill=INK, width=4)
    draw.polygon([(150, 536), (171, 523), (171, 549)], fill=INK)
    draw.text((620, 552), 'Airflow / downstream  ←', font=regular, fill=INK, anchor='ma')
    draw.text((42, 595), 'Chord stations: 0, 0.15, 0.35, 0.60, 0.80   ·   Projected area: 2.9648 m²',
              font=regular, fill='#526366')
    image.save(out / 'Santa_AirfoilWake_layout.png')


def prepare(out):
    ids, area, span = solid_indices(F_POINTS)
    case_dir = out / 'F'
    case_dir.mkdir(parents=True, exist_ok=False)
    ids.tofile(case_dir / 'solid.u32')
    (case_dir / 'case.txt').write_text(
        f'{NX} {NY} {NZ} {1 / RATE:.12g} {STEPS} {STRIDE} {Z0} {len(ids)}\n')
    meta = {
        'case': 'F', 'layout': 'F', 'nx': NX, 'ny': NY, 'nz': NZ,
        'lead': LEAD, 'z0': Z0, 'rate': RATE, 'steps': STEPS,
        'stride': STRIDE, 'bodies': BODY_COUNT,
        'cell_count': NX * NY * NZ, 'area_m2': float(area),
        'U_m_s': U, 'dx_m': 1 / RATE, 'dt_s': DT,
        'slice_z_m': 0.5 / RATE,
    }
    (case_dir / 'meta.json').write_text(json.dumps(meta, indent=2) + '\n')
    require((case_dir / 'case.txt').read_text().split()
            == ['800', '272', '240', '0.04', '60000', '100', '114', '26766'],
            'F case settings differ from the published tunnel domain.')
    layout_preview(out)
    print(f'F prepared: NACA 0018, 12 m chord, {len(F_POINTS)} reindeer, '
          f'{area:.4f} m² projected area, {span:.3f} m body-envelope span.', flush=True)
    print('Air flows toward -X. Existing geometry/placements.csv was not changed.', flush=True)


def allocate_output():
    base = ROOT / 'runs'
    base.mkdir(exist_ok=True)
    stem = 'Santa_AirfoilWake_' + time.strftime('%Y%m%d_%H%M%S')
    out = base / stem
    suffix = 1
    while out.exists():
        out = base / f'{stem}_{suffix}'
        suffix += 1
    out.mkdir()
    return out


def run_solver(folder, device):
    exe = ROOT / 'bin' / ('wind.exe' if os.name == 'nt' else 'wind')
    require(exe.is_file(), 'Missing compiled solver. Run bash build.sh in the project root first.')
    require(device >= 0, 'Select a nonnegative OpenCL device index.')
    require(shutil.disk_usage(folder).free >= 3_000_000_000,
            'Free at least 3 GB for velocity fields and output files.')
    log = folder / 'wind.log'
    started = time.monotonic()
    print('Running F on OpenCL device', device, '| log:', log, flush=True)
    with log.open('wb') as stream, subprocess.Popen([str(exe), str(device)], cwd=folder,
                                                    stdout=stream, stderr=subprocess.STDOUT) as proc:
        while proc.poll() is None:
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                path = folder / 'ux.f32'
                frames = path.stat().st_size // (NX * NY * 4) if path.exists() else 0
                print(f'F   {frames * STRIDE:,} / {STEPS:,} steps   '
                      f'{time.monotonic() - started:.0f} s', flush=True)
    require(proc.returncode == 0 and (folder / 'complete.txt').is_file(),
            'Solver did not complete. Inspect F/wind.log.')
    print(f'Solver finished in {time.monotonic() - started:.1f} s.', flush=True)


def validate(folder):
    require((folder / 'complete.txt').read_text().strip() == str(STEPS),
            'F run is incomplete; inspect wind.log.')
    data = np.loadtxt(folder / 'history.csv', delimiter=',', skiprows=1, ndmin=2)
    times = np.arange(STRIDE, STEPS + 1, STRIDE) * DT
    require(data.shape == (600, 7) and np.isfinite(data).all(), 'Invalid force history.')
    require(np.array_equal(data[:, 0], np.arange(STRIDE, STEPS + 1, STRIDE))
            and np.allclose(data[:, 1], times, rtol=0, atol=1e-6),
            'F force history is missing or has inconsistent sample times.')
    require((folder / 'ux.f32').stat().st_size == 600 * 4 * NX * NY,
            'F run is missing velocity frames.')
    require(np.array_equal(np.sort(np.fromfile(folder / 'solid.u32', '<u4')),
                           np.sort(solid_indices(F_POINTS)[0])), 'F solid mask changed after run.')
    keep = data[:, 1] >= 2 * 32 / U
    require(int(keep.sum()) == 334, 'Unexpected averaging window.')
    return float(data[keep, 2].mean()), int(keep.sum())


def render_wake(folder, out):
    field = np.memmap(folder / 'ux.f32', dtype='<f4', mode='r', shape=(600, NY, NX))
    stops = [-0.4, 0, 0.42, 0.8, 0.93, 1.0, 1.10, 1.3, 1.5]
    rgb = np.array([[142, 29, 60], [218, 67, 46], [255, 157, 72], [240, 214, 119],
                    [146, 133, 96], [14, 38, 53], [12, 114, 139], [68, 197, 201],
                    [202, 250, 242]])
    ramp = np.linspace(-0.4, 1.5, 2048)
    lut = np.stack([np.interp(ramp, stops, channel) for channel in rgb.T], axis=-1).astype('uint8')
    velocity = np.asarray(Image.fromarray(field[-1, ::-1].copy()).resize((1120, 380), Image.Resampling.BILINEAR))
    colors = lut[np.clip(((velocity + 0.4) * (2047 / 1.9)).astype(np.int32), 0, 2047)]
    image = Image.new('RGB', (1200, 560), PAPER)
    draw = ImageDraw.Draw(image)
    title = ImageFont.truetype(str(ROOT / 'fonts/ibm-plex-sans/IBMPlexSans_700Bold.ttf'), 30)
    body_font = ImageFont.truetype(str(ROOT / 'fonts/ibm-plex-sans/IBMPlexSans_400Regular.ttf'), 20)
    mono = ImageFont.truetype(str(ROOT / 'fonts/dm-mono/DMMono_400Regular.ttf'), 19)
    draw.text((40, 30), 'F  /  FINAL SAVED WAKE SLICE', font=title, fill=GREEN)
    draw.text((1160, 37), 't = 5.184 s', font=mono, fill=INK, anchor='ra')
    image.paste(Image.fromarray(colors), (40, 95))
    mask = np.zeros(NX * NY, dtype='uint8')
    solid = np.fromfile(folder / 'solid.u32', dtype='<u4')
    on_slice = solid // (NX * NY) == Z0
    mask[solid[on_slice] % (NX * NY)] = 255
    mask_image = Image.fromarray(mask.reshape(NY, NX)[::-1]).resize((1120, 380), Image.Resampling.NEAREST)
    image.paste('#fffdf3', (40, 95), mask_image)
    draw = ImageDraw.Draw(image)

    def px(x, y):
        return (40 + (LEAD + (x * RATE)) * 1120 / NX,
                95 + (NY / 2 - y * RATE) * 380 / NY)

    for x, y in F_POINTS:
        for ring in RINGS:
            path = [px(x + float(a), y + float(b)) for a, b in ring]
            draw.line(path + path[:1], fill='#142e34', width=2, joint='curve')
    draw.text((42, 496), 'Axial velocity / inlet speed  ·  air flows right to left',
              font=body_font, fill=INK)
    colorbar = Image.fromarray(lut[None, :, :]).resize((740, 22))
    image.paste(colorbar, (420, 526))
    draw.text((412, 538), '−0.4', font=mono, fill=INK, anchor='rm')
    draw.text((1170, 538), '1.5', font=mono, fill=INK, anchor='lm')
    image.save(out / 'Santa_AirfoilWake_wake.png')


def write_summary(out, mean_drag, count):
    _, area, span = solid_indices(F_POINTS)
    d_b, p_b = mean_drag - BASE_B, 100 * (mean_drag / BASE_B - 1)
    d_e, p_e = mean_drag - BASE_E, 100 * (mean_drag / BASE_E - 1)
    data = np.loadtxt(out / 'F/history.csv', delimiter=',', skiprows=1, ndmin=2)
    keep = np.flatnonzero(data[:, 1] >= 2 * 32 / U)
    blocks = np.array_split(keep, 3)
    lines = [
        'Santa wind tunnel | F: NACA 0018 airfoil-path wake formation | 100 km/h',
        'Airflow is toward -X. NACA leading edge x=0; four upper/lower pairs use chord stations 0.15, 0.35, 0.60 and 0.80.',
        f'F mean drag: {mean_drag:.3f} N over {count} samples, 2.30688 to 5.18400 s.',
        f'References over the same window: A pairs {BASE_A:.3f} N, B diverging V {BASE_B:.3f} N, D grid {BASE_D:.3f} N, E converging V {BASE_E:.3f} N.',
        f'F - B: {d_b:+.3f} N ({p_b:+.3f}%). F - E: {d_e:+.3f} N ({p_e:+.3f}%).',
        f'Projected area: A/D 1.3584 m², F {area:.4f} m², B/E 4.0752 m². F maximum body-envelope span: {span:.3f} m.',
        'NACA 0018 profile is used as a plan-view placement envelope, not as a continuous solid airfoil.',
        'One run, fixed bodies, no sleigh or flapping. The block variation is descriptive, not a repeatability estimate.',
        f'Block 1: {data[blocks[0][0], 1]:.5f} to {data[blocks[0][-1], 1]:.5f} s, {data[blocks[0], 2].mean():.3f} N.',
        f'Block 2: {data[blocks[1][0], 1]:.5f} to {data[blocks[1][-1], 1]:.5f} s, {data[blocks[1], 2].mean():.3f} N.',
        f'Block 3: {data[blocks[2][0], 1]:.5f} to {data[blocks[2][-1], 1]:.5f} s, {data[blocks[2], 2].mean():.3f} N.',
        'Adjacent samples are correlated. Block values are descriptive.',
        'Airfoil coordinates reference: UIUC Airfoil Data Site, NACA 0018 (naca0018.dat), https://m-selig.ae.illinois.edu/ads/coord_database.html',
    ]
    text = '\n'.join(lines) + '\n'
    (out / 'summary.txt').write_text(text)
    print(text, flush=True)


def pack_results(out):
    archive = out / 'Santa_AirfoilWake_results.zip'
    entries = ['summary.txt', 'Santa_AirfoilWake_layout.png', 'Santa_AirfoilWake_wake.png',
               'F/case.txt', 'F/meta.json', 'F/solid.u32', 'F/history.csv', 'F/complete.txt']
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as zf:
        for name in entries:
            zf.write(out / name, name)
    print('Compact results:', archive, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--device', type=int, default=0, help='OpenCL device index from python3 run.py smoke')
    parser.add_argument('--prepare-only', action='store_true', help='validate F geometry without starting the GPU')
    args = parser.parse_args()
    read_layout()
    out = allocate_output()
    prepare(out)
    print('Output directory:', out, flush=True)
    if args.prepare_only:
        return
    run_solver(out / 'F', args.device)
    mean_drag, count = validate(out / 'F')
    render_wake(out / 'F', out)
    write_summary(out, mean_drag, count)
    pack_results(out)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError, ImportError, KeyError) as exc:
        sys.exit('Santa airfoil-wake case stopped. ' + str(exc))
