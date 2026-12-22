import { Structures } from './Structures'
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { Link, NavLink, Outlet, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom'
import { Activity, ArrowRight, ChevronLeft, CircleHelp, Dna, FileDown, FlaskConical, GitCompareArrows, History, LayoutDashboard, LockKeyhole, Mail, Menu, Moon, Network, Settings2, ShieldCheck, Sparkles, Sun, UserRound, X } from 'lucide-react'
import { api } from './api'
import type { Analysis } from './types'
import { Dashboard, NewAnalysis, Overview, NetworkPage, GeneExplorer, Ranking, Communities, Enrichment, DiseaseEvidence, Compare, GeneSetIntersection, ResearchDataPage, HistoryPage, Reports, SettingsPage } from './pages'

type User = { id: string; email: string; display_name: string }
type Theme = 'light' | 'dark'
type AppContextValue = { activeId: string | null; setActiveId: (id: string | null) => void; theme: Theme; toggleTheme: () => void }
const AppContext = createContext<AppContextValue>({ activeId: null, setActiveId: () => {}, theme: 'light', toggleTheme: () => {} })
export const useApp = () => useContext(AppContext)

const appPages = [
  { label: 'Overview', slug: 'overview', icon: LayoutDashboard },
  { label: 'Network explorer', slug: 'network', icon: Network },
  { label: 'Gene explorer', slug: 'genes', icon: Dna },
  { label: 'Scoring & ranking', slug: 'scoring', icon: Activity },
  { label: 'Communities', slug: 'communities', icon: GitCompareArrows },
  { label: 'Enrichment', slug: 'enrichment', icon: Sparkles },
  { label: 'Disease evidence', slug: 'disease', icon: ShieldCheck },
  { label: 'Gene comparison', slug: 'compare', icon: GitCompareArrows },
  { label: 'Research data', slug: 'research-data', icon: FileDown },
]

function ThemeToggle({theme,onToggle}:{theme:Theme;onToggle:()=>void}) {
  const Icon=theme==='dark'?Sun:Moon
  const nextTheme=theme==='dark'?'light':'dark'
  const label=nextTheme==='light'?'Light Mode':'Dark Mode'
  return <button className="theme-toggle" onClick={onToggle} aria-label={`Switch to ${label}`} title={`Switch to ${label}`}><Icon size={16}/><span>{label}</span></button>
}

function Shell() {
  const { activeId, theme, toggleTheme } = useApp()
  const [open, setOpen] = useState(false)
  const location = useLocation()
  const close = () => setOpen(false)
  const resultBase = activeId ? `/analysis/${activeId}` : ''
  return <div className="app-shell">
    <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <div className="brand"><div className="brand-mark"><Dna size={21}/></div><div><strong>Bio<span>Lens</span></strong><small>COMPUTATIONAL DISCOVERY STUDIO</small></div><button className="icon-btn mobile-close" onClick={close} aria-label="Close menu"><X size={18}/></button></div>
      <Link className="workspace-switch" to="/structures">3D structure viewer</Link><Link className="workspace-switch" to="/#als">ALS case study <ArrowRight size={14}/></Link>
      <div className="nav-label">DISCOVERY PIPELINE</div>
      <nav className="main-nav">
        <NavLink to="/workspace" end onClick={close}><LayoutDashboard size={17}/> Dashboard <span className="nav-key">01</span></NavLink>
        <NavLink to="/analysis/new" onClick={close}><FlaskConical size={17}/> New analysis <span className="nav-key">02</span></NavLink>
      </nav>
      <div className="nav-label results-nav-label">ANALYSIS TOOLS</div>
      <nav className="main-nav result-nav">
        {appPages.map(({label,slug,icon:Icon}) => <NavLink key={slug} to={resultBase ? `${resultBase}/${slug}` : '/analysis/new'} onClick={close} className={({isActive}) => `${isActive ? 'active' : ''} ${!activeId ? 'nav-disabled' : ''}`}><Icon size={16}/>{label}</NavLink>)}
      </nav>
      <div className="nav-label">LIBRARY</div>
      <nav className="main-nav"><NavLink to="/gene-sets" onClick={close}><GitCompareArrows size={17}/> Gene intersection</NavLink><NavLink to="/history" onClick={close}><History size={17}/> Analysis history</NavLink><NavLink to="/reports" onClick={close}><FileDown size={17}/> Reports & exports</NavLink><NavLink to="/settings" onClick={close}><Settings2 size={17}/> Settings</NavLink></nav>
      <div className="sidebar-bottom"><div className="api-status"><span className="status-dot"/><div><b>Data services</b><small>STRING · Open Targets · g:Profiler</small></div></div></div>
    </aside>
    {open && <button className="scrim" onClick={close} aria-label="Close navigation"/>}
    <div className="main-column">
      <header className="topbar"><button className="icon-btn mobile-menu" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20}/></button><Link className="landing-return" to="/" aria-label="Return to landing page"><ChevronLeft size={14}/><span>Landing</span></Link><div className="breadcrumbs"><span>Workspace</span><ChevronLeft size={13} className="crumb-arrow"/><b>{titleFor(location.pathname)}</b></div><div className="topbar-right"><span className="live-indicator"><i/> Live databases</span><button className="help-button"><CircleHelp size={16}/><span>Help</span></button><ThemeToggle theme={theme} onToggle={toggleTheme}/></div></header>
      <main className="page-content"><Outlet/></main>
      <footer className="app-footer"><span>BioLens <b>·</b> Research & education use only</span><span>STRING data may include functional associations; scores do not establish causation.</span></footer>
    </div>
  </div>
}

function titleFor(path: string) {
  if (path === '/workspace') return 'Dashboard'
  if (path.includes('/analysis/new')) return 'New analysis'
  if (path === '/gene-sets') return 'Gene intersection'
  const page = path.split('/').pop() || ''
  return appPages.find(p => p.slug === page)?.label || ({history:'Analysis history',reports:'Reports & exports',settings:'Settings'} as Record<string,string>)[page] || 'Analysis overview'
}

export function useCurrentAnalysis(): { analysis: Analysis | null; loading: boolean; error: string | null } {
  const { activeId, setActiveId } = useApp()
  const { id } = useParams()
  const targetId = id || activeId
  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    if (!targetId) { setAnalysis(null); return }
    setLoading(true); setError(null)
    api<Analysis>(`/api/analysis/${targetId}`).then(data => { setAnalysis(data); setActiveId(data.id) }).catch(e => setError(e.message)).finally(() => setLoading(false))
  }, [targetId, setActiveId])
  return { analysis, loading, error }
}

export function PageTitle({ eyebrow, title, subtitle, actions }: { eyebrow?: string; title: string; subtitle?: string; actions?: React.ReactNode }) {
  return <div className="page-title-row"><div>{eyebrow && <div className="eyebrow">{eyebrow}</div>}<h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>{actions && <div className="page-actions">{actions}</div>}</div>
}

export function EmptyAnalysis({ text = 'Run an analysis to explore this view.' }: {text?: string}) {
  return <div className="empty-state"><div className="empty-icon"><Dna size={24}/></div><h3>No analysis selected</h3><p>{text}</p><Link className="button button-primary" to="/analysis/new"><FlaskConical size={16}/> Start a new analysis</Link></div>
}

export function LoadState({ loading, error, children }: {loading: boolean; error: string | null; children: React.ReactNode}) {
  if (loading) return <div className="loading-state"><span className="spinner"/> Loading analysis…</div>
  if (error) return <div className="alert alert-error"><b>Could not load this analysis</b><span>{error}</span></div>
  return <>{children}</>
}

export function DataTable({ columns, rows, onRowClick }: {columns: {key:string; label:string; render?:(row:any)=>React.ReactNode}[]; rows:any[]; onRowClick?:(row:any)=>void}) {
  if (!rows.length) return <div className="table-empty">No rows available for this analysis.</div>
  return <div className="table-scroll"><table><thead><tr>{columns.map(c=><th key={c.key}>{c.label}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={r.id||r.gene||r.term||i} onClick={()=>onRowClick?.(r)} className={onRowClick?'clickable-row':''}>{columns.map(c=><td key={c.key}>{c.render ? c.render(r) : String(r[c.key] ?? '—')}</td>)}</tr>)}</tbody></table></div>
}

export function Pill({children, tone='neutral'}:{children:React.ReactNode;tone?:'neutral'|'green'|'blue'|'amber'|'red'}) { return <span className={`pill pill-${tone}`}>{children}</span> }

export function DownloadLink({analysisId, kind, children, className=''}:{analysisId:string;kind:string;children:React.ReactNode;className?:string}) { return <a className={className} href={`/api/analysis/${analysisId}/export/${kind}`} download>{children}</a> }

export default function App() {
  const location = useLocation()
  const navigate = useNavigate()
  const [theme,setTheme]=useState<Theme>(()=>localStorage.getItem('ppi-theme')==='dark'?'dark':'light')
  const [sessionReady,setSessionReady]=useState(false)
  const [sessionError,setSessionError]=useState('')
  useEffect(()=>{document.documentElement.dataset.theme=theme;localStorage.setItem('ppi-theme',theme)},[theme])
  useEffect(()=>{api('/api/session').catch(e=>setSessionError(e.message)).finally(()=>setSessionReady(true))},[])
  const [activeId, setActiveIdState] = useState<string | null>(() => localStorage.getItem('ppi-active-analysis'))
  const setActiveId = useCallback((id: string | null) => { setActiveIdState(id); id ? localStorage.setItem('ppi-active-analysis',id) : localStorage.removeItem('ppi-active-analysis') },[])
  const toggleTheme = useCallback(()=>setTheme(current=>current==='dark'?'light':'dark'),[])
  const context = useMemo(() => ({activeId,setActiveId,theme,toggleTheme}),[activeId,setActiveId,theme,toggleTheme])
  if (!sessionReady) return <div className="auth-loading"><span className="spinner"/> Starting your anonymous workspace…</div>
  if (sessionError) return <div className="auth-loading"><div className="alert alert-error">Could not start an anonymous workspace: {sessionError}</div></div>
  if (location.pathname==='/structures') return <main className="standalone"><Link to="/">← Back to home</Link><Structures/></main>
  if (location.pathname==='/') return <PublicHome onLaunch={()=>navigate('/workspace')} theme={theme} onToggleTheme={toggleTheme}/>
  return <AppContext.Provider value={context}><Routes><Route element={<Shell/>}>
    <Route path="/workspace" element={<Dashboard/>}/><Route path="/analysis/new" element={<NewAnalysis/>}/>
    <Route path="/analysis/:id/overview" element={<Overview/>}/><Route path="/analysis/:id/network" element={<NetworkPage/>}/><Route path="/analysis/:id/genes" element={<GeneExplorer/>}/><Route path="/analysis/:id/scoring" element={<Ranking/>}/><Route path="/analysis/:id/communities" element={<Communities/>}/><Route path="/analysis/:id/enrichment" element={<Enrichment/>}/><Route path="/analysis/:id/disease" element={<DiseaseEvidence/>}/><Route path="/analysis/:id/compare" element={<Compare/>}/><Route path="/analysis/:id/research-data" element={<ResearchDataPage/>}/>
    <Route path="/gene-sets" element={<GeneSetIntersection/>}/><Route path="/history" element={<HistoryPage/>}/><Route path="/reports" element={<Reports/>}/><Route path="/settings" element={<SettingsPage/>}/>
    <Route path="*" element={<Dashboard/>}/></Route></Routes></AppContext.Provider>
}

function StudyDemo(){
  const [cut,setCut]=useState(-8)
  const data=[{name:'Trifluoperazine',scores:[-9.2,-8.2,-8.9]},{name:'Celecoxib',scores:[-8.6,-8,-8]}]
  return <section className="landing-section study" id="als">
    <div className="landing-section-head"><span>INTERACTIVE CASE STUDY / ALS</span><h2>Compare docking scores across targets</h2>
    <p>Selected results from the <a href="https://github.com/shahdhossam000/als-bbb-drug-repurposing">ALS study by Shahd Hossam</a>. Adjust the cutoff to see how many targets each compound retains.</p></div>
    <label>Vina score ≤ {cut.toFixed(1)} kcal/mol <input type="range" min="-10" max="-7" step=".1" value={cut} onChange={e=>setCut(Number(e.target.value))}/></label>
    <div style={{overflowX:'auto'}}><table><thead><tr>{['Compound','AKT1','BCL2','TNF','Passing'].map(x=><th key={x}>{x}</th>)}</tr></thead>
    <tbody>{data.map(d=><tr key={d.name}><th>{d.name}</th>{d.scores.map((v,i)=><td key={i} className={v<=cut?'pass':''}>{v.toFixed(1)} {v<=cut?'✓':''}</td>)}<td>{d.scores.filter(x=>x<=cut).length} / 3</td></tr>)}</tbody></table></div>
    <p>Published computational estimates for three of five hubs. These scores do not establish binding or clinical benefit. No docking runs in this demo.</p>
  </section>
}

function PublicHome({onLaunch,theme,onToggleTheme}:{onLaunch:()=>void;theme:Theme;onToggleTheme:()=>void}) {
  const stages = [
    ['01','Dual-list gene intersection','Intersect two condition gene lists and inspect shared candidates and enrichment.'],
    ['02','PPI network & MCC hubs','Build a STRING interactome and rank hubs with MCC, degree, and betweenness.'],
    ['03','Patient cohort validation','Review GEO cohorts or import differential-expression results with an FDR volcano plot.'],
    ['04','Drug mapping & ADMET','Explore drug–target evidence and imported ADMET / BBB screening results.'],
    ['05','Multi-target docking & MD','Review imported docking matrices and molecular-dynamics metrics across hub targets.'],
    ['06','Scientific dossier','Export a traceable report with methods, results, and limitations.'],
  ]
  const section=useLocation().hash
  useEffect(()=>{if(section) document.getElementById(section.slice(1))?.scrollIntoView()},[section])
  return <main className="biolens-landing">
    <header className="landing-nav"><a className="landing-brand" href="/"><span className="landing-mark"><Dna size={21}/></span><span className="landing-wordmark"><strong>Bio<span>Lens</span></strong><small>COMPUTATIONAL DISCOVERY STUDIO</small></span></a><nav><a href="#pipeline">Pipeline</a><a href="#domains">Therapeutic domains</a><a href="#security">Security</a><Link to="/structures">3D viewer</Link></nav><div className="landing-nav-actions"><ThemeToggle theme={theme} onToggle={onToggleTheme}/><button className="landing-cta" onClick={onLaunch}>Launch workbench <ArrowRight size={15}/></button></div></header>
    <section className="landing-hero"><div className="landing-orbit landing-orbit-one"/><div className="landing-orbit landing-orbit-two"/><div className="landing-eyebrow"><span/> BioLens Studio <i>·</i> Research workbench <i>·</i> Evidence-aware</div><h1>Map protein networks.<br/><em>Explore drug candidates.</em></h1><p>Compare gene lists, rank hubs in STRING networks and review drug evidence alongside your expression and docking results.</p><div className="landing-actions"><button className="landing-cta landing-cta-large" onClick={onLaunch}>Launch research workbench <ArrowRight size={17}/></button><a className="landing-secondary" href="#als">Try interactive ALS demo <ArrowRight size={15}/></a></div><svg className="helix" viewBox="0 0 400 400" aria-hidden="true">
    {[110,154,188].map(r=><circle key={r} cx="200" cy="200" r={r} fill="none" stroke="#75dae340" strokeDasharray={r===154?'2 7':'none'}/>)}
    <g transform="rotate(32 200 200)">{Array.from({length:49},(_,i)=>{
      const y=32+i*7,x=Math.sin(i*Math.PI/16)*65,z=Math.cos(i*Math.PI/16)
      return <g key={i}><line x1={200-x} x2={200+x} y1={y} y2={y} stroke="#77d4ff" opacity=".35"/><circle cx={200-x} cy={y} r={4+2*z} fill="#50efcf"/><circle cx={200+x} cy={y} r={4-2*z} fill="#999aff"/></g>
    })}</g></svg></section>
    <StudyDemo/><section className="landing-section" id="pipeline"><div className="landing-section-head"><span>UNIFIED DISCOVERY PIPELINE</span><h2>Six connected research stages</h2><p>Follow a clear path from gene lists to an evidence-linked scientific report.</p></div><div className="landing-stage-grid">{stages.map(([number,title,description])=><button key={number} className="landing-stage" onClick={onLaunch}><span className="stage-number">STAGE {number}</span><h3>{title}</h3><p>{description}</p><span className="stage-open">Open workbench <ArrowRight size={14}/></span></button>)}</div></section>
    <section className="landing-section landing-domain-section" id="domains"><div className="landing-section-head"><span>REFERENCE BENCHMARK</span><h2>ALS & Neuroinflammation</h2><p>The repository study is the reference case for the workflow. Demo figures and reported values must remain labelled as study results.</p></div><div className="landing-benchmark"><div><b>124</b><span>shared genes</span></div><div><b>111</b><span>STRING network proteins</span></div><div><b>5</b><span>reported hub genes</span></div><div><b>7 / 10</b><span>BBB-positive candidates</span></div><button className="landing-cta" onClick={onLaunch}>Open workbench <ArrowRight size={15}/></button></div></section>
    <section className="landing-section landing-security" id="security"><div><span>PRIVACY & DATA HANDLING</span><h2>Where your data goes</h2></div><div>{[['Workspace storage','The app sends analysis inputs to its server and may store them in the workspace database.'],['External databases','Queries can include gene identifiers and disease names when you use connected research services.'],['Before uploading','Remove personal identifiers from cohort tables and check your data sharing permissions.']].map(([title,body])=><article key={title}><ShieldCheck size={20}/><strong>{title}</strong><p>{body}</p></article>)}</div></section>
    <footer className="landing-footer"><a className="landing-brand landing-brand-footer" href="/"><span className="landing-mark"><Dna size={21}/></span><span className="landing-wordmark"><strong>Bio<span>Lens</span></strong><small>COMPUTATIONAL DISCOVERY STUDIO</small></span></a><span>Research and education</span></footer>
  </main>
}

export function AuthPage({onAuthenticated}:{onAuthenticated:(user:User)=>void}) {
  const [registering,setRegistering]=useState(false)
  const [name,setName]=useState('')
  const [email,setEmail]=useState('')
  const [password,setPassword]=useState('')
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  async function submit(event:React.FormEvent){event.preventDefault();setBusy(true);setError('');try{const user=await api<User>(registering?'/api/auth/register':'/api/auth/login',{method:'POST',body:JSON.stringify({email,password,...(registering?{display_name:name}:{})})});onAuthenticated(user)}catch(e){setError(e instanceof Error?e.message:'Could not authenticate.')}finally{setBusy(false)}}
  return <main className="auth-page"><div className="auth-art"><div className="auth-orbit orbit-a"/><div className="auth-orbit orbit-b"/><div className="auth-mark"><Dna size={28}/></div><div className="auth-copy"><span>BIOLENS RESEARCH WORKBENCH</span><h1>Explore the biology<br/>behind your data.</h1><p>A research workspace for protein interaction networks, disease evidence, and functional enrichment.</p><div className="auth-source-row"><i/> STRING <i/> DGIdb <i/> Enrichr</div></div></div><div className="auth-panel"><div className="auth-panel-inner"><div className="auth-brand"><div className="brand-mark"><Dna size={20}/></div><strong>Bio<span>Lens</span></strong></div><div className="auth-eyebrow">RESEARCH WORKSPACE</div><h2>{registering?'Create your account':'Welcome back'}</h2><p>{registering?'Create an account to save and revisit your analyses.':'Sign in to continue to your saved analysis workspace.'}</p><form className="auth-form" onSubmit={submit}>{registering&&<label><span>Your name</span><div className="auth-input"><UserRound size={16}/><input autoComplete="name" required minLength={2} maxLength={80} value={name} onChange={e=>setName(e.target.value)} placeholder="Researcher name"/></div></label>}<label><span>Email address</span><div className="auth-input"><Mail size={16}/><input type="email" autoComplete="email" required maxLength={254} value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@institution.org"/></div></label><label><span>Password</span><div className="auth-input"><LockKeyhole size={16}/><input type="password" autoComplete={registering?'new-password':'current-password'} required minLength={registering?8:1} maxLength={256} value={password} onChange={e=>setPassword(e.target.value)} placeholder={registering?'At least 8 characters':'Your password'}/></div></label>{error&&<div role="alert" className="alert alert-error">{error}</div>}<button className="button button-primary auth-submit" disabled={busy}>{busy?<><span className="spinner spinner-light"/> Working…</>:<>{registering?'Create workspace':'Sign in'} <ArrowRight size={16}/></>}</button></form><div className="auth-switch">{registering?'Already have an account?':'New to BioLens?'} <button onClick={()=>{setRegistering(v=>!v);setError('')}}>{registering?'Sign in':'Create account'}</button></div><div className="auth-security"><LockKeyhole size={14}/><span>Analyses are saved to this app’s backend and restricted to your signed-in account.</span></div></div></div></main>
}

