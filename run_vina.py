"""Local Vina runner for prepared receptor and ligand files. No web execution."""
import argparse
import csv
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from datetime import datetime, timezone

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receptor", type=Path)
    p.add_argument("ligands", nargs="+", type=Path)
    p.add_argument("--center", nargs=3, type=float, required=True)
    p.add_argument("--size", nargs=3, type=float, required=True)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--exhaustiveness", type=int, default=8)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if not all(map(math.isfinite,a.center+a.size)) or min(a.size)<=0 or not 1<=a.exhaustiveness<=128 or not 0<a.seed<2**31:
        p.error("Invalid grid, seed or search effort")
    files=[a.receptor,*a.ligands]
    for f in files:
        if f.suffix.lower()!='.pdbqt' or not f.is_file() or not re.fullmatch(r'[A-Za-z0-9][\w.-]*',f.stem):
            p.error("Use prepared PDBQT files with simple alphanumeric names")
        if not any(line.startswith(('ATOM  ','HETATM')) for line in f.read_text('ascii').splitlines()):
            p.error(f"No atoms in {f}")
    if len({f.stem.lower() for f in a.ligands})!=len(a.ligands):
        p.error("Use distinct ligand names")
    exe=Path(__file__).resolve().parent/'.runtime'/'vina.exe'
    version=subprocess.check_output([exe,'--version'],text=True).strip()
    a.out.mkdir(parents=True,exist_ok=False)
    meta=dict(vars(a),version=version,started=datetime.now(timezone.utc).isoformat(),
              sha256={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files+[exe]},jobs={})
    def save():
        (a.out/'run.json').write_text(json.dumps(meta,default=str,indent=2))
    grid=[v for key in ('center','size') for axis,n in zip('xyz',getattr(a,key)) for v in ('--'+key+'_'+axis,str(n))]
    with (a.out/'scores.csv').open('w',newline='') as stream:
        w=csv.writer(stream)
        w.writerow(['target','compound','docking_score','score_unit','status','software','seed'])
        for i,f in enumerate(a.ligands,1):
            pose=a.out/f'pose-{i}.pdbqt'
            cmd=[exe,'--receptor',a.receptor.resolve(),'--ligand',f.resolve(),'--out',pose.resolve(),'--seed',str(a.seed),'--cpu','1','--exhaustiveness',str(a.exhaustiveness),*grid]
            job=meta['jobs'][f.stem]=dict(status='running',command=cmd)
            save()
            score=''
            with (a.out/f'job-{i}.log').open('w') as log:
                try:
                    result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=3600)
                    job['returncode']=result.returncode
                    if result.returncode==0 and pose.exists():
                        scores=[float(x.split()[3]) for x in pose.read_text().splitlines() if x.startswith('REMARK VINA RESULT:')]
                        if scores and all(map(math.isfinite,scores)):
                            score=min(scores)
                    job['status']='complete' if score!='' else 'failed'
                except subprocess.TimeoutExpired:
                    job['status']='timeout'
            w.writerow([a.receptor.stem,f.stem,score,'kcal/mol',job['status'],version,a.seed])
            stream.flush()
            save()
    return int(any(j['status']!='complete' for j in meta['jobs'].values()))

if __name__=='__main__':
    raise SystemExit(main())
