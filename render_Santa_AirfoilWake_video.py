#!/usr/bin/env python3
"""Encode the saved F-case velocity slices as a review-ready MP4.

Run from the santa-aerodynamics repository root, passing the F subfolder:
  python3 render_Santa_AirfoilWake_video.py runs/Santa_AirfoilWake_.../F
"""
import argparse
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

NX, NY = 800, 272
RATE, LEAD, Z0 = 25, 650, 114
FPS = 16
F_POINTS = [
    (0.0, 0.0),
    (-1.8, -0.96), (-1.8, 0.96),
    (-4.2, -1.08), (-4.2, 1.08),
    (-7.2, -0.84), (-7.2, 0.84),
    (-9.6, -0.48), (-9.6, 0.48),
]
PAPER, INK, GREEN = '#faf7ef', '#102d34', '#00655c'


def make_lut():
    stops = [-0.4, 0.0, 0.42, 0.8, 0.93, 1.0, 1.10, 1.3, 1.5]
    rgb = np.array([
        [142, 29, 60], [218, 67, 46], [255, 157, 72], [240, 214, 119],
        [146, 133, 96], [14, 38, 53], [12, 114, 139], [68, 197, 201],
        [202, 250, 242],
    ])
    ramp = np.linspace(-0.4, 1.5, 2048)
    return np.stack([np.interp(ramp, stops, channel) for channel in rgb.T], axis=-1).astype('uint8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case_dir', type=Path, help='F folder inside the completed timestamped run')
    parser.add_argument('--fps', type=int, default=FPS, help='video playback rate (default: 16 fps)')
    parser.add_argument('--output', type=Path, help='MP4 path; defaults beside the F folder')
    args = parser.parse_args()

    folder = args.case_dir.resolve()
    root = Path.cwd()
    meta = json.loads((folder / 'meta.json').read_text())
    if meta.get('case') != 'F' or meta.get('layout') != 'F':
        sys.exit('Expected the completed Santa AirfoilWake F case folder.')
    nx, ny, nz = int(meta['nx']), int(meta['ny']), int(meta['nz'])
    rate, lead, z0 = int(meta['rate']), int(meta['lead']), int(meta['z0'])
    history = list(csv.DictReader((folder / 'history.csv').open(newline='')))
    nframes = len(history)
    if nframes == 0:
        sys.exit('No velocity frames found in history.csv.')
    expected = nframes * ny * nx * 4
    if (folder / 'ux.f32').stat().st_size != expected:
        sys.exit(f'ux.f32 size does not match {nframes} saved frames.')
    field = np.memmap(folder / 'ux.f32', dtype='<f4', mode='r', shape=(nframes, ny, nx))
    times = [float(row['t_s']) for row in history]

    outline = json.loads((root / 'geometry' / 'outline.json').read_text())
    font_dir = root / 'fonts'
    title_font = ImageFont.truetype(str(font_dir / 'ibm-plex-sans/IBMPlexSans_700Bold.ttf'), 30)
    body_font = ImageFont.truetype(str(font_dir / 'ibm-plex-sans/IBMPlexSans_400Regular.ttf'), 20)
    mono_font = ImageFont.truetype(str(font_dir / 'dm-mono/DMMono_400Regular.ttf'), 19)

    width, height = 1200, 560
    image_x, image_y, image_w, image_h = 40, 95, 1120, 380
    lut = make_lut()
    mask = np.zeros(nx * ny, dtype='uint8')
    solid = np.fromfile(folder / 'solid.u32', dtype='<u4')
    on_slice = solid // (nx * ny) == z0
    mask[solid[on_slice] % (nx * ny)] = 255
    mask_image = Image.fromarray(mask.reshape(ny, nx)[::-1]).resize(
        (image_w, image_h), Image.Resampling.NEAREST)

    output = args.output or folder.parent / 'Santa_AirfoilWake_video.mp4'
    output = output.resolve()
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        try:
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            sys.exit('Install imageio-ffmpeg in the active .venv: python3 -m pip install imageio-ffmpeg')

    cmd = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-y',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{width}x{height}',
           '-r', str(args.fps), '-i', 'pipe:0', '-an', '-c:v', 'libx264',
           '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-movflags', '+faststart', str(output)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    try:
        for k in range(nframes):
            velocity = np.asarray(Image.fromarray(field[k, ::-1].copy()).resize(
                (image_w, image_h), Image.Resampling.BILINEAR))
            indices = np.clip(((velocity + 0.4) * (2047 / 1.9)).astype(np.int32), 0, 2047)
            colors = lut[indices]
            frame = Image.new('RGB', (width, height), PAPER)
            draw = ImageDraw.Draw(frame)
            draw.text((40, 30), 'F  /  NACA 0018 WAKE-PATH FORMATION',
                      font=title_font, fill=GREEN)
            draw.text((1160, 37), f't = {times[k]:.3f} s',
                      font=mono_font, fill=INK, anchor='ra')
            frame.paste(Image.fromarray(colors), (image_x, image_y))
            frame.paste('#fffdf3', (image_x, image_y), mask_image)
            draw = ImageDraw.Draw(frame)

            def px(x, y):
                return (image_x + (lead + x * rate) * image_w / nx,
                        image_y + (ny / 2 - y * rate) * image_h / ny)

            for x, y in F_POINTS:
                for ring in outline:
                    path = [px(x + float(a), y + float(b)) for a, b in ring]
                    draw.line(path + path[:1], fill='#142e34', width=2, joint='curve')
            draw.text((42, 496), 'Axial velocity / inlet speed  ·  air flows right to left',
                      font=body_font, fill=INK)
            colorbar = Image.fromarray(lut[None, :, :]).resize((740, 22))
            frame.paste(colorbar, (420, 526))
            draw = ImageDraw.Draw(frame)
            draw.text((412, 538), '−0.4', font=mono_font, fill=INK, anchor='rm')
            draw.text((1170, 538), '1.5', font=mono_font, fill=INK, anchor='lm')
            proc.stdin.write(frame.tobytes())
            if (k + 1) % 60 == 0 or k + 1 == nframes:
                print(f'Encoded {k + 1}/{nframes} frames', flush=True)
    except BrokenPipeError:
        proc.stdin.close()
        raise RuntimeError('ffmpeg stopped while encoding the MP4.')
    finally:
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError('ffmpeg failed to encode the video.')
    print(f'Video saved: {output} ({nframes} frames at {args.fps} fps, {nframes / args.fps:.1f} s)')


if __name__ == '__main__':
    main()
