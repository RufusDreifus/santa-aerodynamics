"""Render only saved, instantaneous horizontal slices. No time interpolation."""
import csv,json,sys,subprocess,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
base=Path(__file__).resolve().parent
def read(folder):
 m=json.loads((folder/'meta.json').read_text())
 nx,ny=m['nx'],m['ny']
 times=list(csv.DictReader((folder/'history.csv').open()))
 f=np.memmap(folder/'ux.f32',dtype='<f4',mode='r',shape=(len(times),ny,nx))
 i=np.fromfile(folder/'solid.u32','<u4')
 mask=np.zeros(nx*ny,'uint8');vp=i//(nx*ny)==m['z0'];mask[i[vp]%(nx*ny)]=255
 return m,times,f,mask.reshape(ny,nx)
@lru_cache(None)
def font(t,size):
 path={'b':'ibm-plex-sans/IBMPlexSans_700Bold','r':'ibm-plex-sans/IBMPlexSans_400Regular','t':'fraunces/Fraunces_700Bold','m':'dm-mono/DMMono_400Regular'}[t]
 return ImageFont.truetype(str(base/'fonts'/(path+'.ttf')),size)
def render(folder,movie):
 m,ts,field,mask=read(folder)
 nx,ny=m['nx'],m['ny']
 w=1344;h=round(w*ny/nx/2)*2
 W=1440;H=400+h+214
 solo=m['bodies']==1
 paper='#faf7ef';green='#076560';ink='#112d32';light='#526366';red='#b44325'
 card=Image.new('RGB',(W,H),paper);d=ImageDraw.Draw(card)
 def text(x,y,s,t='b',size=36,c=ink,anchor='ls'):d.text((x,y),s,font=font(t,size),fill=c,anchor=anchor)
 text(48,57,'EVERYDAY FLOW     /     CHRISTMAS WIND TUNNEL','b',33,green)
 text(W-48,57,'R–01    /    '+m['case'].upper(),'m',31,green,'rs')
 d.line((48,83,W-48,83),'#b2bdb5',2)
 title={'A':'Leader + four pairs','D':'Three rows of three','solo':'A reindeer’s wake'}[m['layout']]
 text(45,193,title,'t',80)
 desc='One frozen stride' if solo else 'Nine reindeer in a fixed formation'
 text(48,258,desc+'   ·   100 km/h','r',41)
 deer=Image.open(base/'geometry/Flight.png').convert('RGBA')
 deer=deer.crop(deer.getbbox());deer.thumbnail((306,281),Image.Resampling.LANCZOS)
 card.paste(deer,(W-68-deer.width,99),deer)
 d.line((48,328,142,328),green,4);d.polygon([(47,328),(64,317),(64,339)],green)
 text(163,340,'Airflow','b',35,green)
 text(343,340,'Top view through the torso','r',35,light)
 # Diverging colours centred at the free-stream velocity.
 stops=[-.4,0,.42,.8,.93,1.,1.10,1.3,1.5]
 rgb=np.array([[142,29,60],[218,67,46],[255,157,72],[240,214,119],[146,133,96],[14,38,53],[12,114,139],[68,197,201],[202,250,242]])
 a=np.linspace(-.4,1.5,2048)
 lut=np.stack([np.interp(a,stops,chan) for chan in rgb.T],axis=-1).astype('uint8')
 def color(arr):return lut[np.clip((arr+.4)*(2047/1.9),0,2047).astype(int)]
 top=400
 z=top+h
 text(48,z+66,'Axial velocity ratio','b',35)
 text(48,z+109,'−uX / U∞','r',32,light)
 left=437;ww=949
 card.paste(Image.fromarray(color(np.linspace(-.4,1.5,ww)[None,:])).resize((ww,30)),(left,z+32))
 for v in [-.4,0,.5,1,1.5]:
  xx=left+int((v+.4)/1.9*(ww-1));d.line((xx,z+62,xx,z+74),ink,2)
  text(xx,z+106,'%.1f'%v,'m',27,ink,'ms')
 d.line((48,z+137,W-48,z+137),'#b2bdb5',2)
 text(48,z+183,f'FluidX3D  /  {1000/m["rate"]:.1f} mm grid  /  {nx} × {ny} × {m["nz"]}  /  Qualitative preview','r',31,light)
 white=Image.fromarray(mask[::-1]).resize((w,h),Image.Resampling.NEAREST)
 # Projected body outline for orientation only. White is the actual mid-plane solid.
 silhouette=json.loads((base/'geometry'/'outline.json').read_text())
 loc=[(0.,0.)]
 if not solo:
  with (base/'geometry'/'placements.csv').open() as fh:
   loc=[(float(r['x_m']),float(r['y_m'])) for r in csv.DictReader(fh) if r['case'].startswith(m['layout']+'_')]
 line=Image.new('RGBA',(w*2,h*2));pen=ImageDraw.Draw(line)
 for px,py in loc:
  for ring in silhouette:
   path=[((m['lead']+(x+px)*m['rate'])*2*w/nx,(ny/2-(y+py)*m['rate'])*2*h/ny) for x,y in ring]
   pen.line(path,(12,26,38,145),width=8 if solo else 5,joint='curve')
   pen.line(path,(245,243,218,235),width=4 if solo else 2,joint='curve')
 line=line.resize((w,h),Image.Resampling.LANCZOS)
 def frame(k):
  im=card.copy();draw=ImageDraw.Draw(im)
  field2=np.asarray(Image.fromarray(field[k,::-1].copy()).resize((w,h),Image.Resampling.BILINEAR))
  pic=Image.fromarray(color(field2));pic.paste('#fffdf3',(0,0,w,h),white)
  pic.paste(line,(0,0),line)
  im.paste(pic,(48,top))
  draw.text((W-70,top+54),'t = %.3f s'%float(ts[k]['t_s']),font=font('m',31),anchor='rs',fill='white',stroke_width=2,stroke_fill='#0e2635')
  draw.text((68,z-20),'Solid fill = section    /    Outline = full body',font=font('r',26),anchor='ls',fill='white',stroke_width=2,stroke_fill='#0e2635')
  return im
 frame(-1).save(folder/'wake.png')
 if movie:
  ff=shutil.which('ffmpeg')
  if not ff:
   try:
    import imageio_ffmpeg
    ff=imageio_ffmpeg.get_ffmpeg_exe()
   except ImportError:sys.exit('PNG saved. Install ffmpeg or imageio-ffmpeg to encode MP4.')
  args=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','16','-i','-','-an','-vcodec','libx264','-preset','veryfast','-threads','4','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',str(folder/'wake.mp4')]
  p=subprocess.Popen(args,stdin=subprocess.PIPE)
  for k in range(len(ts)):p.stdin.write(frame(k).tobytes())
  p.stdin.close()
  if p.wait():raise RuntimeError('ffmpeg failed')
if __name__=='__main__':render(Path(sys.argv[1]),'--movie' in sys.argv)
