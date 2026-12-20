"""Render matched, synchronized Santa wakes. Run in the repository root.
python3 Santa_Wakes.py runs/YOUR_BATCH_DIRECTORY
Reads your original data and writes Santa_Wakes.mp4 and Santa_Wakes.png
to the batch directory. --still makes just the PNG from the two saved frames.
"""
import argparse, csv, json, shutil, subprocess, tempfile
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont

base=Path.cwd()
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('batch',type=Path,nargs='?',default=Path('results'))
parser.add_argument('--still',action='store_true')
args=parser.parse_args()
batch=args.batch.resolve()
keys=['A','D']
if not (base/'fonts').exists() or not (batch/'A'/'history.csv').exists():
    parser.error('Launch from the repository root and give the path to the completed original batch.')
ff=shutil.which('ffmpeg')
if not ff:
    import imageio_ffmpeg
    ff=imageio_ffmpeg.get_ffmpeg_exe()
frames={}
for key in keys:
    folder=batch/key
    m=json.loads((folder/'meta.json').read_text())
    h=np.loadtxt(folder/'history.csv',delimiter=',',skiprows=1)
    if (m['layout']!=key or [m[x] for x in ('nx','ny','nz','lead','z0','rate','bodies')]!=[800,272,240,650,114,25,9]
        or abs(m['U_m_s']*3.6-100)>.001 or abs(m['area_m2']-1.3584)>.0001
        or not np.array_equal(h[:,0],np.arange(100,60001,100)) or not np.isfinite(h).all()):
        raise SystemExit('Expected the original matched 60,000-step runs.')
    frames[key]=h
if not np.allclose(frames['A'][:,1],frames['D'][:,1]):raise SystemExit('Frame times differ.')
t=frames['A'][:,1]
ids=np.flatnonzero(t>=2*32/(100/3.6))
a,d=[frames[k][ids,2].mean() for k in keys]
green='#00655c';red='#a53c24';ink='#102d34';grey='#405b60';paper='#faf7ef'
@lru_cache(None)
def font(face,size):
    f={'t':'fraunces/Fraunces_700Bold','b':'ibm-plex-sans/IBMPlexSans_700Bold','r':'ibm-plex-sans/IBMPlexSans_400Regular','m':'dm-mono/DMMono_400Regular'}[face]
    return ImageFont.truetype(str(base/'fonts'/(f+'.ttf')),size)
stops=[-.4,0,.42,.8,.93,1.,1.10,1.3,1.5]
rgb=np.array([[142,29,60],[218,67,46],[255,157,72],[240,214,119],[146,133,96],[14,38,53],[12,114,139],[68,197,201],[202,250,242]])
lut=np.stack([np.interp(np.linspace(-.4,1.5,2048),stops,ch) for ch in rgb.T],axis=-1).astype('uint8')
def color(v):
    return lut[np.clip((v+.4)*(2047/1.9),0,2047).astype(int)]
template=Image.new('RGB',(1080,1350),paper)
p=ImageDraw.Draw(template)
def tx(x,y,text,face='r',sz=30,col=ink,anchor='ls'):
    p.text((x,y),text,font=font(face,sz),anchor=anchor,fill=col)
def rule(y):p.line((36,y,1044,y),'#a2b3ad',2)
tx(36,49,'CHRISTMAS WIND TUNNEL   /   100 km/h','b',26,green)
tx(34,133,'Behind the reindeer','t',73)
tx(36,187,'Top view at chest height','r',32,grey)
p.line((508,176,589,176),green,4)
p.polygon([(496,176),(517,164),(517,188)],green)
tx(609,187,'Airflow','b',31,green)
rule(218)
ys=[300,654]
for (key,title,avg,col),y in zip([('A','One leader + four pairs',a,green),('D','Three rows of three',d,red)],ys):
    p.ellipse((36,y-66,84,y-18),fill=col)
    tx(60,y-31,key,'b',31,paper,'ms')
    tx(100,y-30,title,'b',37,col)
    tx(1044,y-30,f'Mean drag   {avg:,.0f} N','b',32,ink,'rs')
tx(36,965,'Axial velocity / inlet speed','b',25)
for x,v in enumerate(color(np.linspace(-.4,1.5,635))):p.line((389+x,940,389+x,965),tuple(map(int,v)),1)
for v in [-.4,0,.5,1.,1.5]:
    x=389+634*(v+.4)/1.9
    p.line((x,965,x,973),ink,2);tx(x,1000,f'{v:.1f}','m',24,ink,'ms')
tx(36,1046,'Dark blue marks inlet speed. Yellow and orange show slower air.','r',30,grey)
rule(1071)
tx(34,1142,f'{100*(1-a/d):.2f}% less drag in formation A','t',58,green)
tx(36,1199,f'Same frontal area. The paired team needs {(d-a)/36:.2f} kW less','r',35)
tx(36,1243,'to overcome drag at 100 km/h.','r',35)
rule(1271)
tx(36,1318,'FluidX3D   /   40 mm grid   /   Fixed poses   /   No sleigh','r',25,grey)
tx(1044,1318,'Mean   2.307–5.184 s','m',25,grey,'rs')
def page(i):
    pic=template.copy()
    ImageDraw.Draw(pic).text((801,49),f't = {t[i]:.3f} s',font=font('m',27),fill=green,anchor='rs')
    return pic
def save_path(ext):
    name=batch/('Santa_Wakes.'+ext)
    n=1
    while name.exists():
        name=batch/f'Santa_Wakes_{n}.{ext}';n+=1
    return name
deer='crop=1188:1228:138:148,scale=186:192:flags=lanczos'
with tempfile.TemporaryDirectory() as td:
    temp=Path(td)/'chart.png';page(ids[-1]).save(temp)
    inputs=['-i',str(temp),'-i',str(base/'geometry/Flight.png')]
    for k in keys:inputs+=['-i',str(batch/k/'wake.png')]
    output=save_path('png')
    combo=("[1:v]"+deer+"[deer];[0:v][deer]overlay=824:14:format=rgb[bg];"
           "[2:v]crop=1344:352:48:456,scale=1008:264:flags=lanczos[a];"
           "[3:v]crop=1344:352:48:456,scale=1008:264:flags=lanczos[d];"
           "[bg][a]overlay=36:300:format=rgb[mid];[mid][d]overlay=36:654:format=rgb[out]")
    subprocess.run([ff,'-v','error','-filter_complex_threads','2']+inputs+['-filter_complex',combo,'-map','[out]','-frames:v','1',str(output)],check=True)
    print(output,flush=True)
if args.still:raise SystemExit(0)
# Build a scientific plot directly from the saved axial-velocity arrays.
outline=json.loads((base/'geometry/outline.json').read_text())
with (base/'geometry/placements.csv').open() as f:placements=list(csv.DictReader(f))
fields={};masks={};outlines={}
for key in keys:
    folder=batch/key
    if not (folder/'ux.f32').exists() or not (folder/'solid.u32').exists():
        raise SystemExit('Movie needs ux.f32 and solid.u32 in the original Linux run directories.')
    fields[key]=np.memmap(folder/'ux.f32',dtype='<f4',mode='r',shape=(len(t),272,800))
    solid=np.fromfile(folder/'solid.u32','<u4');mask=np.zeros(800*272,'uint8')
    mask[solid[solid//(800*272)==114]%(800*272)]=255
    masks[key]=Image.fromarray(mask.reshape(272,800)[::-1]).resize((1344,456),Image.Resampling.NEAREST)
    layer=Image.new('RGBA',(2688,912));pen=ImageDraw.Draw(layer)
    for r in placements:
        if not r['case'].startswith(key+'_'):continue
        for ring in outline:
            xy=[((650+25*(x+float(r['x_m'])))*2688/800,(136-25*(y+float(r['y_m'])))*912/272) for x,y in ring]
            pen.line(xy,(12,26,38,145),5,joint='curve');pen.line(xy,(245,243,218,235),2,joint='curve')
    outlines[key]=layer.resize((1344,456),Image.Resampling.LANCZOS)
def panel(key,i):
    v=fields[key][i,::-1].copy()
    if not np.isfinite(v).all():raise ValueError('Nonfinite velocity')
    values=np.asarray(Image.fromarray(v).resize((1344,456),Image.Resampling.BILINEAR))
    tile=Image.fromarray(color(values));tile.paste('#fffdf3',(0,0,1344,456),masks[key])
    tile.paste(outlines[key],(0,0),outlines[key])
    return tile.crop((0,56,1344,408)).resize((1008,264),Image.Resampling.LANCZOS)
movie=save_path('mp4')
cmd=[ff,'-v','error','-filter_complex_threads','2','-f','rawvideo','-pixel_format','rgb24','-video_size','1080x1350','-framerate','24','-i','-','-i',str(base/'geometry/Flight.png'),'-filter_complex','[1:v]'+deer+'[d];[0:v][d]overlay=824:14:format=rgb[out]','-map','[out]','-an','-c:v','libx264','-pix_fmt','yuv420p','-threads','4','-crf','15','-preset','fast','-movflags','+faststart',str(movie)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    for idx,i in enumerate(ids):
        pic=page(i)
        for key,y in zip(keys,ys):pic.paste(panel(key,i),(36,y))
        proc.stdin.write(pic.tobytes())
        if idx%50==0: print('Frame',idx+1,'of',len(ids),flush=True)
    proc.stdin.close()
    if proc.wait():raise SystemExit('Video encoder failed')
print(movie)
