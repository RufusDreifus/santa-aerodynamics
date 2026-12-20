"""Linux launcher for the SantaCFD 60,000-step comparison.
Run from the existing Sleigh directory with its virtual environment active.
python3 Santa_Retry.py --fallback
Run the original box first. With --fallback, retry an OpenCL allocation
failure during initialization in a smaller box with all cases matched.
Use --compact to choose the smaller box directly. No edits to solver files.
"""
import os
import re
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile
import numpy as np

ROOT = Path.cwd()
STEPS, STRIDE = 60000, 100
NX, NY, NZ = 800, 272, 240

def prepare(parent, names, ny, nz):
    spec = importlib.util.spec_from_file_location("santa_cases", ROOT/"run.py")
    cases = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cases)
    for name in names:
        cases.cases[name] = (name, 25, NX, ny, nz, 650, nz//2-6, STEPS, STRIDE)
        folder = parent/name
        meta = cases.prepare(name,folder)
        area = 0.4528 if name=="solo" else 1.3584
        count = 2974 if name=="solo" else 26766
        if abs(meta["area_m2"]-area)>1e-6 or (folder/"solid.u32").stat().st_size!=4*count:
            raise ValueError("Unexpected geometry for "+name)

def read_history(p):
    meta = json.loads((p/"meta.json").read_text())
    h = np.loadtxt(p/"history.csv",delimiter=",",skiprows=1,ndmin=2)
    if (h.shape[1]!=7 or not np.isfinite(h).all() or
        not np.array_equal(h[:,0],np.arange(meta["stride"],meta["steps"]+1,meta["stride"])) or
        not np.allclose(h[:,1],h[:,0]*meta["dt_s"],atol=1e-6)):
        raise ValueError("Missing or invalid data for "+str(p))
    return h

def report(parent,names,skip=2):
    h = {k:read_history(parent/k) for k in names}
    meta = json.loads((parent/"A"/"meta.json").read_text())
    steps = h["A"][:,0]
    if any(not np.array_equal(steps,x[:,0]) for x in h.values()):
        raise ValueError("Unmatched times")
    transit = steps * meta["U_m_s"] * meta["dt_s"] / (meta["nx"] * meta["dx_m"])
    keep = np.flatnonzero(transit>=skip)
    if len(keep)<3:
        raise ValueError("Too few samples")
    lines = [f"Grid {meta['nx']} x {meta['ny']} x {meta['nz']} at {meta['dx_m']} m. Compare only cases in this batch.",
             f"Formation A vs D at {meta['U_m_s']*3.6:.1f} km/h",
             f"Discarded the first {skip} flow-through(s). End at {transit[-1]:.2f}.",
             "A advantage = 100 * (D - A) / D. Positive means A has less drag.",
             "Adjacent samples are correlated. Block differences are descriptive.",
             "window,start_s,end_s,samples,A_N,D_N,D_minus_A_N,A_advantage_pct,power_gap_kW"+
             (",solo_N,A_vs_9solo_saving_pct,D_vs_9solo_saving_pct" if "solo" in h else "")]
    for label,ix in [("mean",keep)]+[(f"block{i}",v) for i,v in enumerate(np.array_split(keep,3),1)]:
        a,d = (h[k][ix,2].mean() for k in ("A","D"))
        values=[h["A"][ix[0],1],h["A"][ix[-1],1],len(ix),a,d,d-a,100*(1-a/d),(d-a)*meta["U_m_s"]/1000]
        if "solo" in h:
            solo=h["solo"][ix,2].mean()
            values.extend([solo,100*(1-a/(9*solo)),100*(1-d/(9*solo))])
        lines.append(label+","+",".join(f"{v:.7g}" for v in values))
    print("\n".join(lines))
    (parent/"summary.txt").write_text("\n".join(lines)+"\n")
    out=parent.with_suffix(".zip")
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        z.write(parent/"summary.txt","summary.txt")
        for k in names:
            for file in ("case.txt","meta.json","history.csv","wake.png","complete.txt"):
                if (parent/k/file).is_file():
                    z.write(parent/k/file,k+"/"+file)
    print("Results archive",out)

def memory(folder,tag):
    """Log memory totals only. NVIDIA and OpenCL device indices can differ."""
    lines = []
    if shutil.which("nvidia-smi"):
        try:
            cmd = ["nvidia-smi","--query-gpu=name,memory.total,memory.used,memory.free","--format=csv"]
            res = subprocess.run(cmd,capture_output=True,text=True,timeout=8)
            lines.append((res.stdout or res.stderr).strip())
        except (OSError,subprocess.TimeoutExpired):
            lines.append("Could not query NVIDIA memory")
    f=Path("/proc/meminfo")
    if f.exists():
        lines.extend(x for x in f.read_text().splitlines() if x.startswith(("MemAvailable:", "SwapFree:")))
    msg="\n".join(lines)
    print(msg,flush=True)
    (folder/(tag+".txt")).write_text(msg+"\n")

def solve(exe,device,folder):
    memory(folder,"memory_before")
    log=folder/"wind.log"
    with log.open("wb") as out, subprocess.Popen([str(exe),str(device)],cwd=folder,
            stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as proc:
        while True:
            chunk=os.read(proc.stdout.fileno(),16384)
            if not chunk:
                break
            out.write(chunk)
            sys.stdout.buffer.write(chunk)
            sys.stdout.buffer.flush()
        status=proc.wait()
    done=folder/"complete.txt"
    if status or not done.exists() or done.read_text().strip()!=str(STEPS):
        memory(folder,"memory_after")
        print("Solver stopped. Log saved at",log,flush=True)
        msg=log.read_text(errors="replace")
        history=folder/"history.csv"
        sampled=history.is_file() and len(history.read_text().splitlines())>1
        if (not sampled and re.search(r"error code\s+-4(?![0-9])",msg)
                and ("initialize(" in msg or "buffer allocation failed" in msg)):
            return False
        raise SystemExit("A different error occurred. See wind.log above.")
    read_history(folder)
    return True

def main():
    parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--fallback",action="store_true",help="allow smaller matched batch on allocation failure")
    mode.add_argument("--compact",action="store_true",help="only run 800 x 240 x 192")
    parser.add_argument("--prepare-only",action="store_true")
    parser.add_argument("--device",type=int,default=0,help="OpenCL device ID")
    args=parser.parse_args()
    exe=ROOT/"bin"/"wind"
    names=["A","D","solo"]
    if not all((ROOT/p).is_file() for p in ["run.py","render.py","geometry/body25.csv","geometry/placements.csv"]):
        parser.error("Launch from the repository root")
    if not args.prepare_only and not exe.is_file():
        parser.error("Missing bin/wind. Run bash build.sh in the Sleigh directory.")
    boxes=[("original",NY,NZ)]
    if args.compact or args.fallback:
        boxes.append(("compact",240,192))
    if args.compact:
        boxes=boxes[1:]
    for label,ny,nz in boxes:
        if not args.prepare_only and shutil.disk_usage(ROOT).free < 4*NX*ny*(STEPS//STRIDE)*len(names)+300000000:
            parser.error("Allow 2 GB of free space for this batch")
        parent=ROOT/"runs"/(time.strftime("Santa_retry_%Y%m%d_%H%M%S_")+label+"_"+str(os.getpid()))
        parent.mkdir(exist_ok=False,parents=True)
        print("New results folder",parent,flush=True)
        print(f"Box {NX*.04:g} x {ny*.04:g} x {nz*.04:g} m. Estimated arrays {NX*ny*nz*67/2**20:.0f} MiB.",flush=True)
        prepare(parent,names,ny,nz)
        if args.prepare_only:
            continue
        for name in names:
            folder=parent/name
            print("Starting",name,flush=True)
            if not solve(exe,args.device,folder):
                if label=="original" and args.fallback:
                    print("Allocation failed. Restarting all three in the compact box. Earlier data are preserved.",flush=True)
                    break
                raise SystemExit("OpenCL allocation failed. Check the memory report and run nvidia-smi.")
            subprocess.run([sys.executable,str(ROOT/"render.py"),str(folder)],check=True)
        else:
            report(parent,names)
            return

if __name__=="__main__":
    main()
