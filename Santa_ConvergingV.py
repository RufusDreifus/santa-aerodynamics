#!/usr/bin/env python3
"""Run a mirrored, downstream-converging V case in the Santa FluidX3D project.
Run from the santa-aerodynamics repository root:
  .venv/bin/python Santa_ConvergingV.py --prepare-only
  .venv/bin/python Santa_ConvergingV.py --device 0
The original solver is used without edits. See LICENSE.md.
"""
import argparse, csv, hashlib, importlib.util, json, math, shutil, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT=Path.cwd()
NX,NY,NZ,LEAD,Z0=800,272,240,650,114
STEPS=60000
U=100/3.6
TIMES=np.arange(100,60001,100)*8.64e-5
KEEP=np.flatnonzero(TIMES>=2*32/U)
BASE=1683.488
GRID=1803.367
A_SHA='ca1d03f5551041a1188ffa5934a5d65ce27b9d9251292935de3a2dc5d448e727'
A_POINTS=[(0,0)]+[(-3*j,s*.8) for j in range(1,5) for s in (-1,1)]
B_POINTS=[(0,0)]+[(-3*j,s*.8*j) for j in range(1,5) for s in (-1,1)]
C_POINTS=[(-12,0)]+[(-3*j,s*.8*(4-j)) for j in range(4) for s in (-1,1)]
green='#00655c';red='#a53c24';ink='#102d34';grey='#405b60';paper='#faf7ef';night='#0e2635'
def require(test,msg):
    if not test:raise ValueError(msg)
def digest(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
def read_layout():
    global RINGS
    require((ROOT/'geometry/body25.csv').is_file() and (ROOT/'run.py').is_file(),
            'Start from the santa-aerodynamics repository root where run.py and geometry/ live.')
    for name,expected in [
        ('geometry/body25.csv','4cac17bb4fcb025651fbd4e1023d2be474db1fef3485bd219695dae2dc22f83f'),
        ('src/setup.cpp','e06b7f7cc4e38e1ada541550205c9ee9e17bfbbcbed4f09b433de8291bff2ebc'),
        ('src/defines.hpp','42617634cb2588fcce3a6ae099c089dcae1519e26c6b76fc6f96ee0ad5ce6035')]:
        require(digest(ROOT/name)==expected,'Unexpected '+name+'. Use the original Santa solver files.')
    RINGS=json.loads((ROOT/'geometry/outline.json').read_text())
    with (ROOT/'geometry/placements.csv').open() as f:
        rows=list(csv.DictReader(f))
    for tag,pts in [('A_Pairs',A_POINTS),('B_Vee',B_POINTS)]:
        poses=[tuple(float(r[q+'_m']) for q in 'xyz') for r in rows if r['case']==tag]
        require(len(poses)==9 and np.allclose(sorted(poses),sorted((x,y,0) for x,y in pts)),'Unexpected '+tag+' positions.')
def mask(k):
    pts=np.loadtxt(ROOT/'geometry/body25.csv',dtype=int,delimiter=',')
    formations={'A':A_POINTS,'E':C_POINTS}
    require(k in formations,'Unknown formation '+str(k))
    offsets=np.array([(LEAD+round(x*25),NY//2+round(y*25),Z0) for x,y in formations[k]])
    x,y,z=(pts[None,:,:]+offsets[:,None,:]).reshape(-1,3).T
    idx=(x+NX*(y+NY*z)).astype('<u4')
    require(len(idx)==len(np.unique(idx))==26766 and min(y.min(),NY-1-y.max())>=46,'Geometry check failed.')
    area=len(np.unique(y+NY*z))/625
    expected={'A':1.3584,'E':4.0752}[k]
    require(abs(area-expected)<1e-6,'Unexpected frontal area.')
    return idx
def prepare(out):
    spec=importlib.util.spec_from_file_location('santa_cases',ROOT/'run.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.cases['E']=('E',25,NX,NY,NZ,LEAD,Z0,STEPS,100)
    d=out/'E'
    # Give run.py a private temporary placement table. The project's existing
    # geometry/placements.csv stays untouched.
    with tempfile.TemporaryDirectory(prefix='santa_converging_v_',dir=out) as td:
        temp_root=Path(td)
        (temp_root/'geometry').mkdir()
        shutil.copy2(ROOT/'geometry/body25.csv',temp_root/'geometry/body25.csv')
        with (temp_root/'geometry/placements.csv').open('w',newline='') as f:
            w=csv.writer(f)
            w.writerow(['case','animal','x_m','y_m','z_m'])
            for i,(x,y) in enumerate(C_POINTS,1):
                w.writerow(['E_ConvergingV',f'R{i:02d}',x,y,0.0])
        mod.root=temp_root
        m=mod.prepare('E',d)
    require(np.array_equal(np.sort(mask('E')),np.sort(np.fromfile(d/'solid.u32','<u4'))),'Incorrect converging-V mask.')
    require((d/'case.txt').read_text().split()==['800','272','240','0.04','60000','100','114','26766'],'Case does not match the published domain.')
    require(abs(m['area_m2']-4.0752)<1e-6,'Wrong projected area.')
    print('Converging V verified. Air flows toward -X; the group narrows downstream. Row interval 3 m; lateral step 0.8 m per arm.',flush=True)
    plan(out)
def validate(d,k):
    m=json.loads((d/'meta.json').read_text())
    require(k in ('A','E'),'Unexpected comparison case.')
    expected_area={'A':1.3584,'E':4.0752}[k]
    require(m['layout']==k and [m[p] for p in ('nx','ny','nz','lead','z0','steps','stride','bodies','rate')]==[800,272,240,650,114,60000,100,9,25] and
            math.isclose(m['U_m_s'],U) and math.isclose(m['dt_s'],8.64e-5) and math.isclose(m['area_m2'],expected_area),'Unexpected preset.')
    require((d/'complete.txt').read_text().strip()=='60000','Run incomplete. Check wind.log.')
    a=np.loadtxt(d/'history.csv',delimiter=',',skiprows=1,ndmin=2)
    require(a.shape==(600,7) and np.isfinite(a).all() and np.array_equal(a[:,0],np.arange(100,60001,100)) and
            np.allclose(a[:,1],TIMES,rtol=0,atol=1e-6),'Invalid history.')
    require((d/'ux.f32').stat().st_size==600*4*NX*NY,'Missing velocity frames.')
    require(np.array_equal(np.sort(np.fromfile(d/'solid.u32','<u4')),np.sort(mask(k))),'Wrong solid mask.')
    if k=='A':require(digest(d/'history.csv')==A_SHA,'This is not the archived paired run.')
    return a
def report(out,a):
    e=float(a[KEEP,2].mean())
    require(len(KEEP)==334 and e>0,'Check the averaging window or force sign.')
    delta=e-BASE
    lines=['Santa wind tunnel | downstream-converging V | 100 km/h',
           'Reference A and D are the published means at github.com/RufusDreifus/santa-aerodynamics.',
           'A (pairs) %.3f N, E (converging V) %.3f N, D (grid) %.3f N.'%(BASE,e,GRID),
           'E minus pairs: %+.3f N, %+.2f%% relative to A, %+.3f kW at 100 km/h.'%(delta,100*delta/BASE,delta*U/1000),
           'Positive means more team drag for the converging V. This measures drag, not the energy cost of flight.',
           'Projected area A = 1.3584 m², E = 4.0752 m². Cross-section blockage 1.30% vs 3.90%.',
           'One geometry per team. Fixed reindeer, no sleigh, no flapping wings. This mirrored V is one layout, not a formation optimum.',
           'Mean over 334 observations, %.5f to %.3f s. Three consecutive E block means follow.'%(TIMES[KEEP[0]],TIMES[KEEP[-1]])]
    for j,ix in enumerate(np.array_split(KEEP,3),1):
        lines.append('Block %d: %.5f to %.5f s, %.3f N'%(j,TIMES[ix[0]],TIMES[ix[-1]],a[ix,2].mean()))
    lines.append('Adjacent samples are correlated. Block values are descriptive.')
    text='\n'.join(lines)+'\n'
    (out/'summary.txt').write_text(text)
    print(text,flush=True)
    return e

@lru_cache(None)
def face(style,size):
    name={'t':'fraunces/Fraunces_700Bold','b':'ibm-plex-sans/IBMPlexSans_700Bold','r':'ibm-plex-sans/IBMPlexSans_400Regular','m':'dm-mono/DMMono_400Regular'}[style]
    return ImageFont.truetype(str(ROOT/'fonts'/(name+'.ttf')),size)
def label(pic,x,y,text,style='r',size=30,col=ink,anchor='ls',limit=None):
    pen=ImageDraw.Draw(pic)
    if limit:
        while size>16 and pen.textlength(text,font=face(style,size))>limit:size-=1
    pen.text((x,y),text,font=face(style,size),fill=col,anchor=anchor)
def rule(pic,y):
    ImageDraw.Draw(pic).line((38,y,1042,y),'#a4b8b1',2)
def scheme(points,w,h,clr):
    zoom=3
    pic=Image.new('RGB',(w*zoom,h*zoom),night);pen=ImageDraw.Draw(pic)
    s=min((w-45)/14.5,(h-18)/7.45)*zoom
    def pt(x,y):return (w*zoom/2+(x+6)*s,h*zoom/2-y*s)
    for j in range(-4,1):pen.line([pt(3*j,-3.58),pt(3*j,3.58)],'#29424d',3)
    for side in (-1,1):
        pen.line([pt(0,0)]+[pt(x,y) for x,y in points if y*side>0],clr,5)
    for x,y in points:
        for ring in RINGS:pen.polygon([pt(x+a,y+b) for a,b in ring],fill='#ffcb76' if x==0 else '#fbf8ef')
    return pic.resize((w,h),Image.Resampling.LANCZOS)
def plan(out):
    pic=Image.new('RGB',(1080,1350),paper)
    label(pic,38,58,'CHRISTMAS WIND TUNNEL     /     FOLLOW-UP TEST','b',26,green)
    label(pic,1040,58,'100 km/h','m',26,grey,'rs')
    label(pic,35,144,'Can a converging V cut drag?','t',66,ink,limit=1004)
    label(pic,38,198,'Nine reindeer    /    Top view    /    Air flows right to left','r',31,grey)
    rule(pic,226)
    for y,pts,tag,details,col,tint in [(292,A_POINTS,'A   Rudolph + four pairs','1.3584 m² head-on',green,'#4ebbb1'),(742,C_POINTS,'E   Converging V','4.0752 m² head-on',red,'#e3805f')]:
        label(pic,38,y,tag,'b',36,col)
        label(pic,1042,y,details,'m',27,grey,'rs')
        pic.paste(scheme(pts,1004,365,tint),(38,y+18))
    rule(pic,1172)
    label(pic,38,1232,'Same 3 m row spacing and 0.8 m lateral steps. Which has less drag?','t',38,ink,limit=1004)
    label(pic,38,1298,'FluidX3D   /   40 mm grid   /   Fixed poses   /   No sleigh','r',28,grey,limit=1004)
    pic.save(out/'Santa_ConvergingV_Layouts.png')

def baseline(override):
    paths=[override.resolve()] if override else sorted((ROOT/'runs').glob('*/A'),reverse=True)
    for d in paths:
        try:
            a=validate(d,'A')
            require(abs(float(a[KEEP,2].mean())-BASE)<0.001,'Baseline mean changed.')
            print('Using the published paired wake from',d,flush=True)
            return d
        except (OSError,ValueError,KeyError,TypeError) as e:
            if override: raise ValueError(f'Cannot verify A in {d}. {e}') from e
    print('No archived A fields found. Showing the paired layout and published A mean.',flush=True)
    return None

def encoder():
    path=shutil.which('ffmpeg')
    if path:return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def solve(exe,device,d):
    start=time.monotonic()
    log=d/'wind.log'
    print('Running E on OpenCL device',device,'  Log',log,flush=True)
    with log.open('wb') as out, subprocess.Popen([str(exe),str(device)],cwd=d,stdout=out,stderr=subprocess.STDOUT) as proc:
        try:
            while proc.poll() is None:
                try:proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    f=d/'ux.f32'
                    n=f.stat().st_size//(NX*NY*4) if f.is_file() else 0
                    elapsed=time.monotonic()-start
                    print(f'E   {n*100:,} / 60,000 steps    {elapsed:.0f} s elapsed',flush=True)
        except KeyboardInterrupt:
            proc.terminate()
            raise
    if proc.returncode or not (d/'complete.txt').is_file():
        raise RuntimeError(f'Solver did not complete. See {log}\n'+log.read_bytes()[-1250:].decode(errors='replace'))
    print(f'Solver completed in {time.monotonic()-start:.1f} seconds.',flush=True)

# Match the original axial velocity palette. Pixel locations cover the full box.
def palette():
    stops=[-.4,0,.42,.8,.93,1.,1.10,1.3,1.5]
    rgb=np.array([[142,29,60],[218,67,46],[255,157,72],[240,214,119],[146,133,96],[14,38,53],[12,114,139],[68,197,201],[202,250,242]])
    return np.stack([np.interp(np.linspace(-.4,1.5,2048),stops,ch) for ch in rgb.T],axis=-1).astype('uint8')
LUT=palette()
def color(v):
    return LUT[np.clip((v+.4)*(2047/1.9),0,2047).astype(np.int32)]
def panel(k,d):
    wh=(1000,340)
    pts=A_POINTS if k=='A' else C_POINTS
    layer=Image.new('RGBA',(3000,1020))
    pen=ImageDraw.Draw(layer)
    for x,y in pts:
        for ring in RINGS:
            xy=[((LEAD+25*(x+u))*3000/NX,(NY/2-25*(y+v))*1020/NY) for u,v in ring]
            if d is None:pen.polygon(xy,fill='#fffdf3')
            else:
                pen.line(xy,(12,26,38,150),6,joint='curve')
                pen.line(xy,(245,243,218,235),3,joint='curve')
    outline=layer.resize(wh,Image.Resampling.LANCZOS)
    if d is None:
        tile=Image.new('RGB',wh,night)
        tile.paste(outline,(0,0),outline)
        label(tile,36,150,'Paired layout only','b',33,'#fffdf3')
        label(tile,36,195,'No saved A velocity field','r',26,'#91c6c2')
        return lambda i:tile
    data=np.memmap(d/'ux.f32',dtype='<f4',mode='r',shape=(600,NY,NX))
    solid=mask(k)
    plane=NX*NY
    grid=np.zeros(plane,'uint8')
    grid[solid[solid//plane==Z0]%plane]=255
    body=Image.fromarray(grid.reshape(NY,NX)[::-1]).resize(wh,Image.Resampling.NEAREST)
    def draw(i):
        v=data[i,::-1].copy()
        require(np.isfinite(v).all(),'Invalid velocities in '+str(d))
        tile=Image.fromarray(color(np.asarray(Image.fromarray(v).resize(wh,Image.Resampling.BILINEAR))))
        tile.paste('#fffdf3',(0,0,1000,340),body)
        tile.paste(outline,(0,0),outline)
        return tile
    return draw

def movie(out,b,apath):
    a_panel=panel('A',apath)
    b_panel=panel('E',out/'E')
    page=Image.new('RGB',(1080,1350),paper)
    label(page,40,49,'CHRISTMAS WIND TUNNEL    /    100 km/h','b',26,green)
    label(page,36,128,'Can a converging V cut drag?','t',67,ink,limit=1004)
    rule(page,156)
    for y,tag,drag,col in [(211,'A   Rudolph + four pairs',BASE,green),(619,'E   Converging V',b,red)]:
        label(page,40,y,tag,'b',36,col)
        label(page,1040,y,f'Mean drag  {drag:,.0f} N','m',28,ink,'rs')
    label(page,40,1034,'Axial velocity / inlet speed','b',26,ink)
    ramp=Image.fromarray(color(np.linspace(-.4,1.5,606)[None,:])).resize((606,24))
    page.paste(ramp,(414,1011))
    for v in (-.4,0,.5,1,1.5):
        x=414+round(605*(v+.4)/1.9)
        label(page,x,1065,f'{v:.1f}','m',23,grey,'ms')
    label(page,40,1070,'Air flows right to left','r',24,grey)
    rule(page,1096)
    delta=100*(b-BASE)/BASE
    result=('Mean drag differs by less than 0.1%' if abs(delta)<.1 else
            f'The converging V has {abs(delta):.1f}% '+('more' if delta>0 else 'less')+' drag than the pairs')
    label(page,37,1165,result,'t',47,ink,limit=1000)
    label(page,40,1222,'Head-on area     /     Pairs  1.36 m²     /     Converging V  4.08 m²','r',32,grey,limit=1000)
    rule(page,1252)
    label(page,40,1304,'FluidX3D   /   40 mm grid   /   Fixed poses   /   No sleigh','r',25,grey,limit=665)
    label(page,1040,1304,'Mean  2.307–5.184 s','m',23,grey,'rs')
    tmp=out/'Santa_ConvergingV.part.mp4'
    cmd=[encoder(),'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1080x1350',
         '-framerate','24','-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-threads','4','-crf','16',
         '-preset','fast','-movflags','+faststart',str(tmp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for j,i in enumerate(KEEP):
            pic=page.copy()
            label(pic,1040,49,f't = {TIMES[i]:.3f} s','m',26,grey,'rs')
            pic.paste(a_panel(i),(40,230))
            pic.paste(b_panel(i),(40,638))
            if j==len(KEEP)//2:pic.save(out/'Santa_ConvergingV.png')
            proc.stdin.write(pic.tobytes())
            if j%50==0:print('Rendering',j+1,'of',len(KEEP),flush=True)
        proc.stdin.close()
        require(proc.wait()==0,'Video encoder failed.')
    tmp.replace(out/'Santa_ConvergingV.mp4')
    print('Comparison movie',out/'Santa_ConvergingV.mp4')

def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--device',type=int,default=0,help='OpenCL device index')
    p.add_argument('--baseline',type=Path,help='Archived A folder containing the original paired velocity fields')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--prepare-only',action='store_true',help='Check geometry without starting OpenCL')
    group.add_argument('--render',type=Path,help='Existing Santa_ConvergingV_* run folder to render again')
    args=p.parse_args()
    read_layout()
    if args.render:
        out=args.render.resolve()
        require(out.name.startswith('Santa_ConvergingV_') and (out/'E').is_dir(),'Select a Santa_ConvergingV_* output folder containing E.')
    else:
        out=ROOT/'runs'/time.strftime('Santa_ConvergingV_%Y%m%d_%H%M%S')
        out.mkdir(parents=True,exist_ok=False)
        prepare(out)
    print('Output directory',out,flush=True)
    if args.prepare_only:return
    apath=baseline(args.baseline)
    encoder()
    if not args.render:
        exe=ROOT/'bin/wind'
        require(exe.is_file(),'Missing bin/wind. Run bash build.sh in the original Sleigh folder.')
        require(args.device>=0,'Select a nonnegative OpenCL device index.')
        require(shutil.disk_usage(out).free>=1_000_000_000,'Free at least 1 GB for fields and rendering.')
        solve(exe,args.device,out/'E')
    a=validate(out/'E','E')
    b=report(out,a)
    if args.render:plan(out)
    with zipfile.ZipFile(out/'Santa_ConvergingV_results.zip','w',zipfile.ZIP_DEFLATED) as z:
        for entry in ['summary.txt','E/case.txt','E/meta.json','E/solid.u32','E/history.csv','E/complete.txt','Santa_ConvergingV_Layouts.png']:
            z.write(out/entry,entry)
    movie(out,b,apath)
    print('Data and summary',out/'Santa_ConvergingV_results.zip')
if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,ValueError,ImportError,KeyError) as e:
        sys.exit('Santa converging-V run stopped. '+str(e))
