"""Reproducible, one-device reindeer cases. Python 3.9+. Run with --help."""
import argparse, csv, json, os, shutil, sys, subprocess, time
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
# Body at x=lead, y=ny/2. Position indices reference cell faces.
# name: (layout, cells/metre, Nx, Ny, Nz, leader x, body z, total steps, sample cadence)
cases={'smoke':('solo',25,192,112,112,132,50,160,40),
       'pilot':('solo',25,192,112,112,132,50,3840,40),
       'solo':('solo',25,400,208,192,290,90,12000,60),
       'close':('solo',40,512,288,256,366,118,16000,80)}
for key in ('A','D'):
 cases[key]=(key,25,800,280,240,650,114,20000,100)
 cases[key+'fine']=(key,30,960,336,288,780,137,24000,120)
def prepare(case,folder,steps=None):
 layout,rate,nx,ny,nz,lead,z0,total,stride=cases[case]
 if steps is not None:total=steps
 xyz=np.loadtxt(root/'geometry'/f'body{rate}.csv',dtype=np.int64,delimiter=',')
 pos=[(0,0,0)]
 if layout!='solo':
  with (root/'geometry'/'placements.csv').open() as h:
   pos=[tuple(float(r[k+'_m']) for k in 'xyz') for r in csv.DictReader(h) if r['case'].startswith(layout+'_')]
  assert len(pos)==9
 offsets=np.array(pos)*rate
 if not np.allclose(offsets,np.rint(offsets)):raise ValueError('Body origins must snap to cell faces')
 pts=xyz[None,:,:]+np.rint(offsets).astype(int)[:,None,:]+[lead,ny//2,z0]
 x,y,z=pts.reshape(-1,3).T
 assert (pts>0).all() and (pts<[nx-1,ny-1,nz-1]).all()
 ix=x+nx*(y+ny*z)
 assert len(np.unique(ix))==len(ix) and len(ix)>0
 assert int(ix.max())<2**32
 # Sample the first horizontal cell above the torso origin.
 meta=dict(case=case,layout=layout,nx=nx,ny=ny,nz=nz,lead=lead,z0=z0,rate=rate,steps=total,stride=stride,
           bodies=len(pos),cell_count=nx*ny*nz,area_m2=float(len(np.unique(y+ny*z))/rate**2),
           U_m_s=100/3.6,dx_m=1/rate,dt_s=0.06/(rate*(100/3.6)),slice_z_m=0.5/rate)
 folder.mkdir(exist_ok=False,parents=True)
 ix.astype('<u4').tofile(folder/'solid.u32')
 (folder/'case.txt').write_text(f'{nx} {ny} {nz} {1/rate:.12g} {total} {stride} {z0} {len(ix)}\n')
 (folder/'meta.json').write_text(json.dumps(meta,indent=2))
 print(f'{case} | {nx} x {ny} x {nz} | {len(ix)} solid cells | {meta["area_m2"]:.4f} m² frontal | {nx*ny*nz*67/1e9:.2f} GB including force field',flush=True)
 return meta
def main():
 a=argparse.ArgumentParser(description='R01 • single-device FluidX3D setup')
 a.add_argument('case',choices=cases,nargs='+')
 a.add_argument('--device',type=int,help='OpenCL device ID. Defaults to FluidX3D automatic selection')
 a.add_argument('--prepare',action='store_true',help='write inputs only')
 a.add_argument('--steps',type=int,help='override run length, e.g. 200 for a device check')
 a.add_argument('--movie',action='store_true',help='encode the slice movie with ffmpeg after each run')
 args=a.parse_args()
 if args.steps is not None and args.steps<1:a.error('positive step count required')
 exe=root/'bin'/('wind.exe' if os.name=='nt' else 'wind')
 if not args.prepare and not exe.exists():a.error('compile first, see README.md')
 for case in args.case:
  out=root/'runs'/(case+'_'+time.strftime('%Y%m%d_%H%M%S'))
  if out.exists():out=out.with_name(out.name+'_'+str(time.time_ns()))
  meta=prepare(case,out,args.steps);print('Folder:',out,flush=True)
  if args.prepare: continue
  cmd=[str(exe)]+([] if args.device is None else [str(args.device)])
  t=time.monotonic()
  subprocess.run(cmd,cwd=out,check=True)
  if not (out/'complete.txt').is_file():sys.exit('FluidX3D stopped before completion. Check the console output.')
  print('Elapsed %.1f s'%(time.monotonic()-t),flush=True)
  subprocess.run([sys.executable,str(root/'render.py'),str(out)]+(['--movie'] if args.movie else []),check=True)
if __name__=='__main__':main()
