import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, ArrowRight, ChevronLeft, Database, ExternalLink, FlaskConical, Maximize2, Minimize2, PlayCircle, RotateCcw, X } from 'lucide-react'
import { DEMO_ANALYSIS, DEMO_GENE_SET_LEFT, DEMO_GENE_SET_RIGHT, DEMO_GENE_SET_RESULT, DEMO_STAGES } from './demoData'
import { ThemeToggle, useApp } from '../App'

type ArchKey = 'researcher'|'frontend'|'backend'|'networkx'|'db'|'external'
const ARCH: Record<ArchKey,{title:string;text:string}> = {
  researcher:{title:'Researcher',text:'Provides gene lists, selects organism/settings, and interprets outputs. The researcher remains responsible for scientific judgement.'},
  frontend:{title:'React + TypeScript frontend',text:'Renders the workspace, forms, tables, Cytoscape network, and 3Dmol viewer. Handles guided interaction and presentation mode.'},
  backend:{title:'Python + FastAPI backend',text:'Validates requests, calls data providers, runs analysis orchestration, and returns structured JSON for the UI.'},
  networkx:{title:'NetworkX analysis engine',text:'Computes graph metrics (degree, betweenness, closeness, PageRank, MCC, communities, density) from the interaction graph.'},
  db:{title:'Database storage',text:'Stores analyses and research records. Local default is SQLite; deployed environments can use Supabase/PostgreSQL via DATABASE_URL.'},
  external:{title:'External biological resources',text:'Sources such as STRING, MyGene/Open Targets/g:Profiler/Enrichr/DGIdb/PubChem/RCSB can provide evidence. Demo mode uses saved labeled examples when live calls are unavailable.'},
}

function useDemoState(){
  const [index,setIndex]=useState(()=>Number(localStorage.getItem('biolens-demo-index')||'0')||0)
  const [notesOpen,setNotesOpen]=useState(true)
  useEffect(()=>{localStorage.setItem('biolens-demo-index',String(index))},[index])
  return {index,setIndex,notesOpen,setNotesOpen,reset:()=>{setIndex(0);setNotesOpen(true);localStorage.removeItem('biolens-demo-index')}}
}

export function DemoLandingCard(){
  return <div className="hero-card demo-hero-card"><div className="hero-glow"/><div className="hero-content"><div className="pill pill-green"><span className="tiny-dot"/> University defense mode</div><h2>Presentation Demo<br/><em>guided, reliable, labeled.</em></h2><p>Walk through BioLens with saved example outputs, presenter notes, and no live API dependency. Demo data is clearly labeled and separate from real research analyses.</p><div className="demo-hero-actions"><Link to="/demo" className="button button-light"><PlayCircle size={16}/> Start Presentation Demo</Link><span className="demo-hero-note">17 stages · keyboard navigation · reset anytime</span></div></div></div>
}

export function PresentationDemo(){
  const nav=useNavigate(); useLocation(); const {setActiveId,theme,toggleTheme}=useApp()
  const {index,setIndex,notesOpen,setNotesOpen,reset}=useDemoState()
  const [arch,setArch]=useState<ArchKey>('frontend')
  const [fullscreen,setFullscreen]=useState(false)
  const stage = DEMO_STAGES[Math.min(Math.max(index,0),DEMO_STAGES.length-1)]
  const progress = Math.round(((index+1)/DEMO_STAGES.length)*100)

  useEffect(()=>{ // keep demo analysis available for workspace pages
    localStorage.setItem('biolens-demo-analysis', JSON.stringify(DEMO_ANALYSIS))
    localStorage.setItem('biolens-demo-intersection', JSON.stringify({left: DEMO_GENE_SET_LEFT.join('\n'), right: DEMO_GENE_SET_RIGHT.join('\n'), leftName:'Alzheimer GWAS list (illustrative)', rightName:'Microglia-related list (illustrative)'}))
    setActiveId(DEMO_ANALYSIS.id)
  },[setActiveId])

  useEffect(()=>{ const onKey=(e:KeyboardEvent)=>{ if((e.target as HTMLElement)?.tagName?.match(/INPUT|TEXTAREA|SELECT/)) return; if(e.key==='ArrowRight') setIndex(i=>Math.min(DEMO_STAGES.length-1,i+1)); if(e.key==='ArrowLeft') setIndex(i=>Math.max(0,i-1)); if(e.key==='Escape') setFullscreen(false) }; window.addEventListener('keydown',onKey); return ()=>window.removeEventListener('keydown',onKey)},[setIndex])
  useEffect(()=>{ const onFs=()=>setFullscreen(!!document.fullscreenElement); document.addEventListener('fullscreenchange',onFs); return ()=>document.removeEventListener('fullscreenchange',onFs)},[])

  const go=(n:number)=>setIndex(Math.min(DEMO_STAGES.length-1,Math.max(0,n)))
  const toggleFs=async()=>{ if(!document.fullscreenElement) await document.documentElement.requestFullscreen?.(); else await document.exitFullscreen?.() }

  const loadDemoIntoWorkspace = async () => {
    localStorage.setItem('biolens-demo-analysis', JSON.stringify(DEMO_ANALYSIS))
    localStorage.setItem('biolens-demo-intersection', JSON.stringify({left: DEMO_GENE_SET_LEFT.join('\n'), right: DEMO_GENE_SET_RIGHT.join('\n'), leftName:'Alzheimer GWAS list (illustrative)', rightName:'Microglia-related list (illustrative)'}))
    setActiveId(DEMO_ANALYSIS.id)
  }

  const exitDemo=()=>{ nav('/workspace') }

  return <div className={`demo-shell ${fullscreen?'is-fullscreen':''}`}>
    <div className="demo-topbar">
      <div className="demo-topbar-left">
        <Link to="/" className="landing-return"><ChevronLeft size={14}/><span>Landing</span></Link>
        <div>
          <div className="eyebrow">PRESENTATION DEMO MODE</div>
          <div className="demo-title-row"><strong>BioLens defense walkthrough</strong><span className="demo-badge">Saved labeled demo data</span></div>
        </div>
      </div>
      <div className="demo-topbar-actions">
        <span className="demo-counter">Stage {index+1} / {DEMO_STAGES.length}</span>
        <button className="button button-ghost" onClick={reset}><RotateCcw size={15}/> Reset Demo</button>
        <button className="button button-ghost" onClick={toggleFs}>{fullscreen?<Minimize2 size={15}/>:<Maximize2 size={15}/>} {fullscreen?'Exit fullscreen':'Fullscreen'}</button>
        <button className="button button-secondary" onClick={exitDemo}><X size={15}/> Exit Demo</button>
        <ThemeToggle theme={theme} onToggle={toggleTheme}/>
      </div>
    </div>
    <div className="demo-progress"><span style={{width:`${progress}%`}}/></div>

    <div className="demo-layout">
      <aside className="demo-nav card">
        <div className="section-heading"><h2>Stages</h2><span className="demo-small">{progress}%</span></div>
        <div className="demo-stage-list">
          {DEMO_STAGES.map((s,i)=>(<button key={s.id} className={`demo-stage-item ${i===index?'active':''}`} onClick={()=>go(i)}><span>{String(i+1).padStart(2,'0')}</span><div><b>{s.title}</b><small>{s.short}</small></div></button>))}
        </div>
        <div className="demo-safe-note"><ShieldLike/> Demo uses saved/labeled fixtures. No live API calls required.</div>
      </aside>

      <main className="demo-main">
        <section className="card demo-stage-card">
          <div className="demo-stage-head">
            <div>
              <div className="eyebrow">STAGE {index+1}</div>
              <h1>{stage.title}</h1>
              <p className="demo-stage-sub">{stage.short}. Use the real BioLens workspace views through the buttons below; this panel keeps the explanation and presenter notes.</p>
            </div>
            <div className="demo-stage-controls">
              <button className="button button-ghost" onClick={()=>go(index-1)} disabled={index===0}><ArrowLeft size={15}/> Previous</button>
              <button className="button button-primary" onClick={()=>go(index+1)} disabled={index===DEMO_STAGES.length-1}>Next <ArrowRight size={15}/></button>
            </div>
          </div>

          <StageBody stageId={stage.id} arch={arch} setArch={setArch} onLoadDemo={loadDemoIntoWorkspace} />

          <div className="demo-inline-actions">
            {stage.route && <Link className="button button-secondary" to={stage.route} onClick={loadDemoIntoWorkspace}>Open this feature in BioLens <ExternalLink size={14}/></Link>}
            <Link className="button button-ghost" to="/structures">Open 3D viewer</Link>
            <button className="button button-ghost" onClick={()=>setNotesOpen(v=>!v)}>{notesOpen?'Hide':'Show'} presenter notes</button>
          </div>
        </section>

        {notesOpen && <section className="card demo-notes">
          <div className="section-heading"><h2>Presenter notes</h2><span className="demo-small">Readable defense script</span></div>
          <div className="demo-notes-grid">
            <Note label="What to say" text={stage.say}/>
            <Note label="What to point at" text={stage.point}/>
            <Note label="Why this feature matters" text={stage.why}/>
            <Note label="Likely professor question" text={stage.question}/>
            <Note label="Concise suggested answer" text={stage.answer}/>
            <Note label="Scientific interpretation limitation" text={stage.limitation}/>
          </div>
        </section>}
      </main>
    </div>
  </div>
}

function Note({label,text}:{label:string;text:string}){ return <div className="demo-note"><span>{label}</span><p>{text}</p></div> }
function ShieldLike(){ return <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 2 20 6v6c0 5-3.5 7.5-8 10-4.5-2.5-8-5-8-10V6l8-4Z"/></svg> }

function StageBody({stageId,arch,setArch,onLoadDemo}:{stageId:string;arch:ArchKey;setArch:(k:ArchKey)=>void;onLoadDemo:()=>Promise<void>}){
  if(stageId==='intro') return <div className="demo-two-col">
    <div>
      <h3>What BioLens is</h3>
      <p>BioLens is a web-based research workspace for building and interpreting protein-protein interaction (PPI) networks from gene lists, with evidence panels for disease, enrichment, drugs, and research records.</p>
      <h3>Problem it addresses</h3>
      <p>Biological evidence is scattered across databases and file formats. BioLens organizes mapping, network analysis, and supporting evidence into one traceable workflow.</p>
      <h3>Main research objective</h3>
      <p>Help researchers prioritize and inspect candidate genes/proteins in context, using transparent metrics and labeled evidence sources.</p>
    </div>
    <div className="demo-visual card-lite">
      <div className="demo-arch-mini">
        {['Gene list','Mapping','PPI network','Metrics & evidence','Report/export'].map((s,i)=>(<div key={s} className="demo-arch-step"><span>{i+1}</span><b>{s}</b></div>))}
      </div>
      <p className="demo-caption">Simple flow: input genes → map IDs → build network → compute/rank evidence → export.</p>
    </div>
  </div>

  if(stageId==='architecture') return <div className="demo-two-col">
    <div className="demo-arch-grid">
      {([
        ['researcher','Researcher'],['frontend','React + TypeScript frontend'],['backend','Python + FastAPI backend'],['networkx','NetworkX analysis engine'],['db','Database storage'],['external','External biological resources']
      ] as [ArchKey,string][]).map(([k,label])=>(
        <button key={k} className={`demo-arch-node ${arch===k?'active':''}`} onClick={()=>setArch(k)}>{label}</button>
      ))}
    </div>
    <div className="demo-visual card-lite"><div className="eyebrow">COMPONENT</div><h3>{ARCH[arch].title}</h3><p>{ARCH[arch].text}</p><div className="demo-caption">Click each component to explain its role. This diagram reflects the actual project architecture.</div></div>
  </div>

  if(stageId==='dashboard') return <div className="demo-two-col">
    <div>
      <p><b>Saved demonstration analysis:</b> {DEMO_ANALYSIS.title}</p>
      <ul className="demo-bullets">
        <li><b>Analysis history:</b> previous runs are saved and can be reopened.</li>
        <li><b>Workspace navigation:</b> overview, network, ranking, enrichment, disease, research data, structures, reports.</li>
        <li><b>Available features:</b> mapping, network metrics, graph visualization, exports, 3D viewer.</li>
        <li><b>Saved results:</b> this demo opens precomputed labeled outputs for reliability.</li>
      </ul>
      <button className="button button-primary" onClick={onLoadDemo}><Database size={15}/> Load saved demo analysis into workspace</button>
    </div>
    <div className="card-lite demo-visual">
      <div className="demo-kpis">
        <div><span>Mapped</span><b>10/10</b></div><div><span>Nodes</span><b>10</b></div><div><span>Edges</span><b>18</b></div><div><span>Components</span><b>1</b></div>
      </div>
      <p className="demo-caption">Labeled demo values from the saved Alzheimer’s example analysis.</p>
    </div>
  </div>

  if(stageId==='discovery') return <div className="demo-two-col">
    <div>
      <p><b>Theme:</b> Alzheimer’s disease (curated demonstration list).</p>
      <p>BioLens can use Open Targets for disease-associated targets. For defense reliability, this stage uses a <b>curated, labeled</b> example gene list.</p>
      <div className="demo-gene-chips">{['APP','PSEN1','PSEN2','APOE','MAPT','BACE1','CLU','SORL1','TREM2','SNCA'].map(g=><span key={g} className="demo-chip">{g}</span>)}</div>
      <p className="demo-caption">Provenance: curated demonstration list based on common Alzheimer’s literature genes; Open Targets is the intended live source in normal workflow.</p>
    </div>
    <div className="card-lite demo-visual"><h3>Open Targets role</h3><p>Open Targets aggregates target-disease evidence (genetics, literature, etc.). BioLens can surface association scores and evidence counts. <b>Never interpret association score as probability of causation.</b></p></div>
  </div>

  if(stageId==='intersection') return <div>
    <div className="demo-two-col">
      <div className="card-lite demo-visual"><h3>{DEMO_GENE_SET_RESULT.left_name}</h3><div className="demo-gene-chips">{DEMO_GENE_SET_LEFT.map(g=><span key={g} className="demo-chip">{g}</span>)}</div></div>
      <div className="card-lite demo-visual"><h3>{DEMO_GENE_SET_RESULT.right_name}</h3><div className="demo-gene-chips">{DEMO_GENE_SET_RIGHT.map(g=><span key={g} className="demo-chip">{g}</span>)}</div></div>
    </div>
    <div className="demo-kpis" style={{marginTop:12}}>
      <div><span>Shared</span><b>{DEMO_GENE_SET_RESULT.overlap_count}</b></div><div><span>Left only</span><b>{DEMO_GENE_SET_RESULT.left_only.length}</b></div><div><span>Right only</span><b>{DEMO_GENE_SET_RESULT.right_only.length}</b></div><div><span>Jaccard</span><b>{DEMO_GENE_SET_RESULT.jaccard_index.toFixed(2)}</b></div>
    </div>
    <div className="demo-venn"><div className="venn-a">Left only<br/><b>{DEMO_GENE_SET_RESULT.left_only.join(', ')}</b></div><div className="venn-ab">Shared<br/><b>{DEMO_GENE_SET_RESULT.overlap.join(', ')}</b></div><div className="venn-b">Right only<br/><b>{DEMO_GENE_SET_RESULT.right_only.join(', ')}</b></div></div>
    <p className="demo-caption">Worked example (illustrative): overlap = 2 genes (APP, APOE). Union = 10 unique genes. Jaccard = 2/10 = 0.20 = 20%. Left overlap = 2/6 = 33.33%. Right overlap = 2/6 = 33.33%.</p>
  </div>

  if(stageId==='mapping') return <div className="card-lite demo-visual">
    <table className="data-table"><thead><tr><th>Query</th><th>Status</th><th>Mapped symbol</th><th>Note</th></tr></thead><tbody>
      <tr><td>APP</td><td>Mapped</td><td>APP</td><td>STRING ID 9606.ENSP00000284981</td></tr>
      <tr><td>PSEN1</td><td>Mapped</td><td>PSEN1</td><td>Example mapped seed</td></tr>
      <tr><td>AP0E</td><td>Unmapped</td><td>—</td><td>Typo example (should be APOE)</td></tr>
      <tr><td>PSN1</td><td>Ambiguous</td><td>PSEN1?</td><td>Ambiguous/alias example; user should confirm organism/context</td></tr>
      <tr><td>APP</td><td>Duplicate</td><td>APP</td><td>Duplicate query example; deduplicated before analysis</td></tr>
    </tbody></table>
    <p className="demo-caption">Demonstration mapping summary: 10 mapped / 10 submitted for the saved analysis (100%). The extra rows above illustrate unmapped/ambiguous/duplicate cases.</p>
  </div>

  if(stageId==='config') return <div className="demo-kpis">
    <div><span>Network type</span><b>Functional</b></div><div><span>Confidence</span><b>0.70</b></div><div><span>Organism</span><b>Homo sapiens (9606)</b></div><div><span>Seeds</span><b>10</b></div><div><span>Partner expansion</span><b>Off</b></div><div><span>Extra partners</span><b>10 (not used)</b></div>
    <p className="demo-caption" style={{gridColumn:'1/-1'}}>Example settings (labeled): functional network includes broader evidence-supported associations; physical would focus on physical contact evidence. Threshold 0.70 keeps medium/high-confidence edges.</p>
  </div>

  if(stageId==='network') return <div className="demo-two-col"><div className="card-lite demo-visual"><h3>How to read the graph</h3><ul className="demo-bullets"><li><b>Nodes</b> = genes/proteins.</li><li><b>Edges</b> = STRING-supported associations.</li><li><b>Confidence weights</b> = edge strength (0-1).</li><li><b>Density</b> = observed edges / possible edges (0.40).</li><li><b>Average degree</b> = mean connections per node (3.6).</li><li><b>Connected components</b> = disconnected subnetworks (1).</li></ul></div><div className="card-lite demo-visual"><h3>Functional vs physical</h3><p><b>Functional network:</b> proteins may work in related processes (including indirect evidence).</p><p><b>Physical network:</b> evidence for physical binding/complex membership.</p><p className="demo-caption">Use the real Network page to zoom, drag, search, and click nodes.</p></div></div>

  if(stageId==='ranking') return <div className="card-lite demo-visual">
    <p><b>Formula (displayed):</b> Network Importance = (Normalized Degree Centrality + Normalized Betweenness + Normalized PageRank) / 3. <b>MCC is separate.</b></p>
    <table className="data-table"><thead><tr><th>Gene</th><th>Degree</th><th>Betweenness</th><th>PageRank</th><th>NIS</th><th>MCC (separate)</th></tr></thead><tbody>
      {DEMO_ANALYSIS.results.metrics!.slice(0,5).map(m=><tr key={m.gene}><td>{m.gene}</td><td>{m.degree_centrality_normalized.toFixed(2)}</td><td>{m.betweenness_centrality_normalized.toFixed(2)}</td><td>{m.pagerank_normalized.toFixed(2)}</td><td>{m.network_importance_score.toFixed(2)}</td><td>{m.mcc ?? '—'}</td></tr>)}
    </tbody></table>
    <p className="demo-caption">Illustrative arithmetic (APP): (1.00 + 1.00 + 1.00) / 3 = 1.00. This is a saved demo example; values depend on the selected graph.</p>
  </div>

  if(stageId==='explorer') return <div className="card-lite demo-visual"><h3>Gene Explorer (APP example)</h3><ul className="demo-bullets"><li><b>Symbol:</b> APP (Amyloid-beta precursor protein)</li><li><b>UniProt:</b> P05067 · <b>Ensembl:</b> ENSG00000142192 · <b>Chromosome:</b> 21</li><li><b>Network role:</b> highest NIS in demo graph (degree 7, betweenness 0.31, PageRank 0.17).</li><li><b>Interpretation:</b> central in this example network; centrality is not alone proof of causation.</li></ul><p className="demo-caption">Source labels shown in real Gene Explorer: MyGene/NCBI/UniProt/Ensembl links where available.</p></div>

  if(stageId==='communities') return <div className="demo-two-col"><div className="card-lite demo-visual"><h3>Communities (demo)</h3><table className="data-table"><thead><tr><th>Community</th><th>Size</th><th>Density</th><th>Genes</th></tr></thead><tbody>{DEMO_ANALYSIS.results.communities!.map(c=><tr key={c.community}><td>C{c.community+1}</td><td>{c.protein_count}</td><td>{c.density.toFixed(2)}</td><td>{c.genes.join(', ')}</td></tr>)}</tbody></table></div><div className="card-lite demo-visual"><h3>Meaning</h3><p>Communities are groups of nodes more connected to each other than to the rest of the graph. In the network view, node colors correspond to community membership.</p><p className="demo-caption">Exploratory structure only; community boundaries can change with method/graph.</p></div></div>

  if(stageId==='enrichment') return <div className="card-lite demo-visual"><table className="data-table"><thead><tr><th>Source</th><th>Term</th><th>Adjusted p-value</th><th>Overlap</th></tr></thead><tbody>{DEMO_ANALYSIS.results.enrichment!.map((e,i)=><tr key={i}><td>{e.source}</td><td>{e.term}</td><td>{e.adjusted_p_value.toExponential(2)}</td><td>{e.intersection_size}/{e.query_size}</td></tr>)}</tbody></table><p className="demo-caption">Saved example enrichment rows (labeled). GO BP/MF/CC, KEGG, Reactome are supported. Adjusted p-values control false discoveries; enrichment is statistical over-representation, not proof of disease causation.</p></div>

  if(stageId==='disease') return <div className="card-lite demo-visual"><table className="data-table"><thead><tr><th>Gene</th><th>Disease</th><th>Association score</th><th>Evidence count</th><th>Sources</th></tr></thead><tbody>{(DEMO_ANALYSIS.results.disease_evidence||[]).map((d:any,i:number)=><tr key={i}><td>{d.gene}</td><td>Alzheimer&apos;s disease (demo)</td><td>{Number(d.score).toFixed(2)}</td><td>{(d as any).evidence_count||'-'}</td><td>{((d as any).sources||[]).join(', ')||d.source||'-'}</td></tr>)}</tbody></table><p className="demo-caption">Example Open Targets-style rows (labeled). Association score summarizes evidence; it is <b>not a probability of causation</b>. Network importance and disease association are different signals.</p></div>

if(stageId==='research') return <div className="card-lite demo-visual"><h3>Research Data (safe demo records)</h3><table className="data-table"><thead><tr><th>Category</th><th>Example record (labeled)</th><th>Provenance</th></tr></thead><tbody>
    <tr><td>Drug–target evidence</td><td>BACE1 — Verubecestat (example), inhibitor</td><td>Imported/demo record; source field shown in table</td></tr>
    <tr><td>DGIdb records</td><td>Gene-drug interaction score/source</td><td>DGIdb/imported record when available</td></tr>
    <tr><td>Expression results</td><td>logFC / adjusted p-value rows</td><td>Imported by user (CSV/TSV)</td></tr>
    <tr><td>ADMET / BBB</td><td>BBB penetration / toxicity flags</td><td>Imported by user; not computed in-browser</td></tr>
    <tr><td>Docking results</td><td>Affinity (kcal/mol) per target-ligand</td><td>Imported from docking run; Vina not run on Vercel</td></tr>
    <tr><td>Molecular dynamics</td><td>RMSD/RMSF/stability metrics</td><td>Imported from MD software output</td></tr>
  </tbody></table><p className="demo-caption">BioLens computes network metrics. Drug/disease/enrichment can be retrieved from sources when configured/live. Expression/ADMET/docking/MD are imported records with explicit provenance. No clinical conclusions are fabricated.</p></div>

  if(stageId==='structure') return <div className="demo-two-col"><div className="card-lite demo-visual"><h3>3D structure viewer</h3><p>The Structures page uses 3Dmol.js to visualize PDB/PDBQT/SDF/MOL files. Controls include representation, spin, opacity, fit, and pose/model selection.</p><p><b>Demo structure:</b> 1IEP (included asset) — labeled as a <b>molecular visualization and software-testing demonstration</b>.</p><p className="demo-caption">The browser viewer does not run molecular simulations or docking.</p></div><div className="card-lite demo-visual"><h3>What to show</h3><ul className="demo-bullets"><li>Load 1IEP demo structure.</li><li>Rotate/zoom and switch representation.</li><li>Explain this validates file parsing/rendering, not binding efficacy.</li></ul><Link className="button button-primary" to="/structures"><FlaskConical size={15}/> Open 3D viewer</Link></div></div>

  if(stageId==='reports') return <div className="card-lite demo-visual"><h3>Exports</h3><div className="demo-gene-chips">{['PDF report','CSV tables','JSON','GraphML','PNG','ZIP package'].map(x=><span key={x} className="demo-chip">{x}</span>)}</div><p style={{marginTop:12}}>Sample report contents (labeled demo): analysis metadata, mapped inputs, network summary, top ranked genes, enrichment/disease evidence, provenance/limitations, and export timestamp.</p><p className="demo-caption">Open Reports in workspace for the real export buttons. In demo mode exports are labeled as demonstration outputs when using the saved demo analysis.</p></div>

  if(stageId==='results') return <div className="demo-two-col"><div className="card-lite demo-visual"><h3>Demonstrated / checked</h3><ul className="demo-bullets"><li>Demonstrated: mapping, intersection, network build, ranking, enrichment/disease/research panels, 3D viewer, exports.</li><li>Saved example outputs: Alzheimer demo analysis + intersection fixture.</li><li>Historical software checks: frontend build and backend tests run during development (see runbook/report).</li></ul></div><div className="card-lite demo-visual"><h3>Limitations / future work</h3><ul className="demo-bullets"><li>Limitations: external APIs may be unavailable; imported data quality varies; no clinical claims.</li><li>Proposed (not completed): broader benchmarking, new-cohort validation, expanded clinical/drug workflow validation.</li></ul><p className="demo-caption">Transparent status: demonstrated software workflow ≠ clinical validation.</p></div></div>

  return <div>Stage not found.</div>
}
