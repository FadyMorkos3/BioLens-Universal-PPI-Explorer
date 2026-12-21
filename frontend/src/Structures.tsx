import {useEffect,useRef,useState} from 'react'

let library:Promise<any>|undefined
function loadLibrary(){
  return library ??= new Promise((resolve,reject)=>{
    const script=document.createElement('script')
    script.src='/mol/build/3Dmol-min.js'
    script.onload=()=>resolve((window as any)['3Dmol'] || (window as any).$3Dmol)
    script.onerror=()=>{library=undefined;reject(Error('Unable to load 3Dmol.'))}
    document.head.append(script)
  })
}

type Structure={name:string,format:string,models:string[]}
async function readStructure(file:File){
  if(file.size>10*1024*1024) throw Error('File exceeds 10 MB.')
  const format=file.name.split('.').pop()?.toLowerCase()||''
  if(!['pdb','pdbqt','sdf','mol'].includes(format)) throw Error('Choose PDB, PDBQT, SDF or MOL.')
  const text=await file.text()
  if(text.includes('\0'))throw Error('Expected text coordinates.')
  const models=text.split(format.startsWith('pdb')?/^ENDMDL.*$/m:/^\$\$\$\$.*$/m).filter(m=>format.startsWith('pdb')?/^(ATOM  |HETATM)/m.test(m):m.includes('M  END'))
  if(!models.length)throw Error('No structure records found.')
  return {name:file.name,format:format==='mol'?'sdf':format,models}
}

function RunSetup(){
  const [fields,setFields]=useState(['','','','','','','',''])
  const [effort,setEffort]=useState(8)
  const [seed,setSeed]=useState(42)
  const labels=['Receptor filename','Ligand filename','Center X','Center Y','Center Z','Size X','Size Y','Size Z']
  const valid=fields.every((v,i)=>i<2?/^[a-z0-9][a-z0-9_.-]*\.pdbqt$/i.test(v):v.trim()!==''&&Number.isFinite(+v)&&(i<5||+v>0))&&Number.isInteger(effort)&&effort>=1&&effort<=128&&Number.isInteger(seed)&&seed>0&&seed<2147483648
  return <details className="vina-setup"><summary>Configure a local AutoDock Vina run</summary>
    <p>Put prepared PDBQT files in the project folder. Enter filenames only. Choose a justified search box in angstroms for this receptor. The viewer does not prepare structures.</p>
    <div className="review-controls">{labels.map((label,i)=><label key={label}>{label}<input type={i<2?'text':'number'} step="any" value={fields[i]} onChange={e=>setFields(fields.map((v,j)=>i===j?e.target.value:v))}/></label>)}
    <label>Exhaustiveness<input type="number" min="1" max="128" value={effort} onChange={e=>setEffort(+e.target.value)}/></label>
    <label>Seed<input type="number" min="1" value={seed} onChange={e=>setSeed(+e.target.value)}/></label></div>
    {valid?<><p>Run in PowerShell from the project folder. Use a new output directory for each job.</p>
    <code>{String.raw`.\.venv\Scripts\python.exe run_vina.py ${fields[0]} ${fields[1]} --center ${fields.slice(2,5).map(Number).join(' ')} --size ${fields.slice(5).map(Number).join(' ')} --seed ${seed} --exhaustiveness ${effort} --out vina-results`}</code></>:<p>Provide two .pdbqt names without spaces, six coordinates and positive box sizes. Use an integer seed and effort from 1 to 128.</p>}
    <p>Check run.json for progress. Load pose-1.pdbqt above and import scores.csv under Research data → Docking. Each run stays on your computer.</p>
  </details>
}

export function Structures(){
  const box=useRef<HTMLDivElement>(null)
  const viewer=useRef<any>(null)
  const [files,setFiles]=useState<(Structure|undefined)[]>([])
  const [pose,setPose]=useState(0)
  const [style,setStyle]=useState('cartoon')
  const [message,setMessage]=useState('')
  const [error,setError]=useState('')
  useEffect(()=>{
    const el=box.current!
    const observer=new ResizeObserver(()=>viewer.current?.resize())
    observer.observe(el)
    return ()=>{observer.disconnect();viewer.current?.clear();viewer.current=null;el.replaceChildren()}
  },[])
  useEffect(()=>{
    let disposed=false
    if(!files.some(Boolean)){viewer.current?.clear();viewer.current?.render();setMessage('');return}
    setMessage('Loading coordinates…')
    loadLibrary().then(lib=>{
      if(disposed)return
      const v=viewer.current??=lib.createViewer(box.current,{backgroundColor:'#101d32'})
      v.clear()
      const descriptions=files.map((f,i)=>{
        if(!f)return ''
        const source=f.models[i?pose:0]
        // ENDROOT terminates the root group, not the complete PDBQT model.
        const coordinates=f.format==='pdbqt'?source.split(/\r?\n/).filter(line=>/^(ATOM  |HETATM)/.test(line)).join('\n'):source
        const model=v.addModel(coordinates,f.format,{keepH:true})
        const atoms=model.selectedAtoms({})
        if(f.format==='pdbqt'&&atoms.length!==coordinates.split('\n').length){v.clear();v.render();throw Error('Incomplete PDBQT atom list.')}
        if(!atoms.length||atoms.some((a:any)=>![a.x,a.y,a.z].every(Number.isFinite)))throw Error('Invalid coordinates.')
        model.setStyle({},i?{stick:{colorscheme:'orangeCarbon',radius:.22}}:style==='cartoon'?{cartoon:{color:'spectrum'},line:{opacity:.25}}:{stick:{radius:.12}})
        return f.name+' · '+atoms.length+' atoms'
      })
      v.zoomTo();v.render()
      setMessage(descriptions.filter(Boolean).join(' / '))
    }).catch(e=>{if(!disposed)setMessage('Cannot display structure. Check WebGL and file format. '+e.message)})
    return ()=>{disposed=true}
  },[files,pose,style])
  return <div className="mol-review">
    <h3>Structure & pose viewer</h3>
    <p>Open local PDB, PDBQT or SDF files in the same coordinate frame. Files stay in this tab. PDBQT bonds are inferred for display. Drag to rotate and scroll to zoom.</p>
    <div className="review-controls">{['Receptor','Ligand or Vina output'].map((label,i)=><label key={label}>{label}<input type="file" accept=".pdb,.pdbqt,.sdf,.mol" onChange={async e=>{
      const file=e.target.files?.[0];if(!file)return
      e.target.value=''
      try{const f=await readStructure(file);setError('');setPose(0);setFiles(old=>{const next=[...old];next[i]=f;return next})}catch(err:any){setError(err.message)}
    }}/></label>)}
    <select aria-label="Receptor style" value={style} onChange={e=>setStyle(e.target.value)}><option value="cartoon">Backbone</option><option value="stick">Sticks</option></select>
    {files[1]&&<select aria-label="Pose" value={pose} onChange={e=>setPose(+e.target.value)}>{files[1].models.map((m,i)=><option key={i} value={i}>Pose {i+1} {m.match(/REMARK VINA RESULT:\s*(-?[\d.]+)/)?.[1]}</option>)}</select>}
    <button onClick={async()=>{
      try{
        const response=await fetch('/mol/1iep-poses.pdbqt')
        if(!response.ok) throw Error('Example unavailable')
        const sample=await readStructure(new File([await response.text()],'1IEP-example.pdbqt'))
        setPose(0);setFiles([undefined,sample]);setError('')
      }catch(e:any){setError(e.message)}
    }}>Try 1IEP ligand poses</button>
    <button onClick={()=>{setFiles([]);setPose(0);setError('')}}>Clear</button></div>
    {files[1]?.name==='1IEP-example.pdbqt'&&<p>Local Vina 1.2.7 software test · 1IEP tutorial · seed 42 · exhaustiveness 1 · kcal/mol. Ligand only. Unrelated to the ALS case study.</p>}
    {error&&<p role="alert">{error}</p>}<p aria-live="polite">{message}</p>
    <div ref={box} style={{display:files.some(Boolean)?'block':'none',position:'relative',height:410,overflow:'hidden',borderRadius:14}}/>
    <RunSetup/>
  </div>
}

type Row=Record<string,any>
export function RankingPanel({rows,matrix:Matrix}:{rows:Row[],matrix:(props:{rows:Row[]})=>React.ReactElement}){
  const [cut,setCut]=useState(-8)
  const [selected,setSelected]=useState('')
  const best=new Map<string,Row>()
  let excluded=0
  for(const row of rows){
    if(!/^(complete|completed|success|succeeded|done)$/i.test(row.status)||row.score_unit!=='kcal/mol'||!Number.isFinite(row.docking_score)){excluded++;continue}
    const key=JSON.stringify([row.compound,row.target])
    if(!best.has(key)||best.get(key)!.docking_score>row.docking_score)best.set(key,row)
  }
  const scores=[...best.values()].sort((a,b)=>a.docking_score-b.docking_score)
  const targets=[...new Set(scores.map(r=>r.target))]
  const target=selected||targets[0]
  const ranking=scores.filter(r=>r.target===target)
  const coverage=new Map<string,{n:number,pass:number}>()
  for(const r of scores){
    const c=coverage.get(r.compound)||{n:0,pass:0}
    c.n++;if(r.docking_score<=cut)c.pass++;coverage.set(r.compound,c)
  }
  const max=Math.max(1,...ranking.map(r=>Math.abs(r.docking_score)))
  return <><p>Lowest completed score per pair in kcal/mol. {excluded} rows excluded by status, unit or missing score. Matrix shows up to 30 × 30 pairs.</p>
    <Matrix rows={scores}/>
    {!!scores.length&&<><div className="review-controls"><label>Rank by target <select value={target} onChange={e=>setSelected(e.target.value)}>{targets.map(t=><option key={t}>{t}</option>)}</select></label>
    <label>Cutoff ≤ {cut.toFixed(1)} kcal/mol<input type="range" min="-20" max="0" step=".1" value={cut} onChange={e=>setCut(+e.target.value)}/></label></div>
    <p>Top 50 by selected target · bar length shows magnitude · coverage includes all scored targets</p>
    {ranking.slice(0,50).map(r=>{const c=coverage.get(r.compound)!;return <div className="score-line" key={r.compound}><strong>{r.compound}</strong><meter min={0} max={max} value={Math.abs(r.docking_score)}/><span>{r.docking_score.toFixed(2)}</span><span>{c.pass} pass · {c.n}/{targets.length} scored</span></div>})}</>}
    <details><summary>Job status and original scores</summary>{rows.slice(0,500).map((r,i)=><p key={i}>{r.target} · {r.compound} · {r.status} · {r.docking_score??'—'} {r.score_unit}</p>)}</details></>
}

