import {useEffect, useRef, useState} from 'react'
import {ArrowRight, ArrowUpRight, Bookmark, ChevronDown, CodeXml, Grid2X2, Layers, List, Megaphone, Menu, Palette, Plus, Scale, Search, SlidersHorizontal, Sparkles, X, Zap, ChartNoAxesCombined, Check} from 'lucide-react'
import catalog from './catalog.json'
import rates from './rates.json'
import Budget from './Budget'
import Artwork from './Artwork'

type Tool = (typeof catalog)[number]
const featured = ['notion','figma','zapier','chatgpt','claude','asana','canva','framer','perplexity','cursor','hubspot','grammarly']
const copy:Record<string,string> = {
  notion:'Organize notes, manage projects, and build a shared knowledge base in one workspace.',
  figma:'Design interfaces, build prototypes, and collaborate with your team in real time.',
  chatgpt:'An AI assistant for writing, brainstorming, coding, and everyday problem-solving.',
  canva:'Create presentations, social posts, and branded graphics with a drag-and-drop editor.',
  claude:'Analyze long documents, write content, and work through complex questions with AI.',
  zapier:'Connect your favorite apps and automate repetitive tasks without writing code.',
  cursor:'Write, edit, and understand code with AI assistance in your editor.',
}
const limits: Record<string,string> = Object.fromEntries(Object.entries(rates).map(([id,r])=>[id,r.free]))
const plans: Record<string,string> = {
  ...Object.fromEntries(Object.entries(rates).map(([id,r])=>[id,r.url])),
  chatgpt:'https://chatgpt.com/pricing/', claude:'https://claude.com/pricing'
}
const matchups = [
  ['asana-vs-notion','Asana vs Notion','Do you need a task tracker or a shared wiki? Compare project views and file limits.'],
  ['canva-vs-figma','Canva vs Figma','Choose between publishing brand assets and prototyping an interface.'],
  ['make-vs-zapier','Make vs Zapier','Check how each platform counts work before automating a high-volume process.'],
]
const tools = [...catalog].sort((a,b)=> (featured.includes(a.id)?featured.indexOf(a.id):100) - (featured.includes(b.id)?featured.indexOf(b.id):100))
const categories = [...new Set(tools.map(t=>t.category))].sort()
const quick = ['All tools','AI Assistants','Productivity','Design','Marketing','Development','Sales','Automation']
const icons = [Grid2X2,Sparkles,Layers,Palette,Megaphone,CodeXml,ChartNoAxesCombined,Zap]
const shell = 'mx-auto w-[91%] max-w-[1224px]'
const control = 'flex items-center justify-center gap-2 rounded-lg border border-line bg-white px-3 h-10 text-sm font-semibold hover:border-brand hover:text-brand'
const primary = 'inline-flex items-center justify-center gap-2 rounded-lg bg-ink px-5 py-3 text-sm font-bold text-white hover:bg-brand'
const hasFree = (t:Tool)=>!!plans[t.id] || t.free===true
const summary = (t:Tool)=>copy[t.id]||t.summary
const profile = (t:Tool)=>`/tools/${t.id}.html`
function measure(event:string,ids:string[]){
  const analytics=window as Window & {gtag?:(type:string,event:string,fields:Record<string,string>)=>void}
  analytics.gtag?.('event',event,{tool_ids:ids.join(','),page_location:location.origin+location.pathname})
}
function Logo({tool,small=false}:{tool:Tool,small?:boolean}){
  const [error,setError]=useState(false)
  const size=small?'size-7':'size-12'
  return tool.logo&&!error?<img alt="" src={tool.logo} onError={()=>setError(true)} className={`${size} rounded-[11px] object-contain`}/>:<span className={`${size} grid place-items-center rounded-xl bg-paper font-bold text-brand`}>{tool.name[0]}</span>
}
function load(key:string):string[]{
  try{return JSON.parse(localStorage.getItem(key)||'[]').filter((id:string)=>tools.some(t=>t.id===id))}catch{return []}
}
function matches(t:Tool,q:string){
  const text=[t.name,t.category,t.id,copy[t.id],t.summary,limits[t.id],hasFree(t)?'free plan':''].join(' ').toLowerCase()
  return q.toLowerCase().trim().split(/\s+/).every(word=>text.includes(word))
}
function Modal({title,close,children}:{title:string,close:()=>void,children:React.ReactNode}){
  const ref=useRef<HTMLDialogElement>(null)
  useEffect(()=>{const node=ref.current!; node.showModal();return ()=>node.close()},[])
  return <dialog ref={ref} aria-label={title} onCancel={close} onClick={e=>{if(e.target===ref.current)close()}} className="w-[94vw] max-w-3xl rounded-2xl text-inherit backdrop:bg-black/35">
    <div className="p-6 sm:p-8"><div className="mb-6 flex items-center justify-between"><h2 className="text-2xl font-bold tracking-tight">{title}</h2><button aria-label="Close" onClick={close}><X/></button></div>{children}</div>
  </dialog>
}
export default function App(){
  const params=new URLSearchParams(location.search)
  const [query,setQuery]=useState(params.get('q')||'')
  const [input,setInput]=useState(query)
  const [category,setCategory]=useState(categories.find(c=>c===params.get('cat'))||quick[0])
  const [menu,setMenu]=useState('')
  const [sort,setSort]=useState('Featured')
  const [list,setList]=useState(false)
  const [filters,setFilters]=useState<string[]>([])
  const [limit,setLimit]=useState(12)
  const [saved,setSaved]=useState(()=>load('tn-saved'))
  const shared=[...new Set(params.get('compare')?.split(',')??[])].filter(id=>tools.some(t=>t.id===id)).slice(0,3)
  const [compared,setCompared]=useState(()=>shared.length?shared:load('tn-compare'))
  const [savedOnly,setSavedOnly]=useState(params.has('saved'))
  const [budget,setBudget]=useState<string[]|null>(()=>params.has('budget')?[...new Set(params.get('budget')!.split(','))].filter(id=>tools.some(t=>t.id===id)).slice(0,3):null)
  function openBudget(ids:string[]){setMenu('');setBudget(ids);measure('budget_open',ids)}
  const [detail,setDetail]=useState<Tool>()
  useEffect(()=>{if(detail)measure('tool_preview',[detail.id])},[detail])
  const [compare,setCompare]=useState(params.has('compare'))
  const [shareFeedback,setShareFeedback]=useState('')
  useEffect(()=>{
    setShareFeedback('')
    const url=new URL(location.href)
    if(compare&&compared.length)url.searchParams.set('compare',compared.join(','))
    else url.searchParams.delete('compare')
    if(!budget)url.searchParams.delete('budget')
    if(compare&&compared.length>=2)measure('tool_comparison',compared)
    history.replaceState(null,'',url)
  },[compare,compared,budget])
  async function share(){
    const link=new URL(location.pathname,location.origin)
    link.searchParams.set('compare',compared.join(','))
    try{
      await navigator.clipboard.writeText(link.href)
      setShareFeedback('Link copied')
    }catch{
      setShareFeedback(link.href)
    }
  }
  const [pick,setPick]=useState('')
  const results=useRef<HTMLElement>(null)
  const search=useRef<HTMLInputElement>(null)
  useEffect(()=>{
    function esc(e:KeyboardEvent){
      if(e.key==='Escape')setMenu('')
      if(e.key==='/'&&!['INPUT','TEXTAREA'].includes((e.target as HTMLElement).tagName)&&!detail&&!compare&&!budget){e.preventDefault();search.current?.focus()}
    }
    document.addEventListener('keydown',esc)
    return ()=>document.removeEventListener('keydown',esc)
  },[detail,compare,budget])
  useEffect(()=>{
    try{localStorage.setItem('tn-saved',JSON.stringify(saved));localStorage.setItem('tn-compare',JSON.stringify(compared))}catch{/* Session-only in private browsers */}
  },[saved,compared])
  function browse(cat=quick[0],term='',only=false,scroll=true){
    setCategory(cat); setQuery(term); setInput(term); setLimit(12); setMenu('');setSavedOnly(only);if(scroll||cat===quick[0]&&!term&&!only)setFilters([])
    const url=new URL(location.href)
    url.search='';url.hash=''
    if(only)url.searchParams.set('saved','1')
    if(term)url.searchParams.set('q',term)
    if(cat!==quick[0])url.searchParams.set('cat',cat)
    history.replaceState(null,'',url)
    if(scroll)results.current?.scrollIntoView({behavior:'smooth'})
  }
  function toggle(ids:string[],id:string){return ids.includes(id)?ids.filter(i=>i!==id):[...ids,id]}
  useEffect(()=>{if(location.hash==='#picker')results.current?.scrollIntoView()},[])
  const selected=compared.map(id=>tools.find(t=>t.id===id)!)
  const choices=tools.filter(t=>matches(t,pick)&&!compared.includes(t.id))
  const suggestions=tools.filter(t=>matches(t,input)).sort((a,b)=>Number(b.name.toLowerCase().startsWith(input.toLowerCase()))-Number(a.name.toLowerCase().startsWith(input.toLowerCase()))).slice(0,5)
  const visible=tools.filter(t=>(!filters.includes('Plan limits reviewed')||limits[t.id])&&(!savedOnly||saved.includes(t.id))&&(category===quick[0]||category===t.category)&&matches(t,query)&&
    (!filters.includes('Free plan')||hasFree(t))&&(!filters.includes('Decision-ready')||t.status==='Decision-ready')&&(!filters.includes('Sources available')||t.sources>0))
  if(sort==='A–Z')visible.sort((a,b)=>a.name.localeCompare(b.name))
  if(sort==='Most sources')visible.sort((a,b)=>b.sources-a.sources)
  function dropdown(name:string){setMenu(menu===name?'':name)}
  const popup='absolute z-40 mt-2 rounded-2xl border border-line bg-white p-2 shadow-xl shadow-black/10'
  const item='flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium hover:bg-[#eef3eb] hover:text-brand'
  const resources=[['Buying guides','best/index'],['Comparisons','compare/index'],['Alternatives','alternatives/index'],['Workflow explorer','tools/workflow-explorer'],['Stack analyzer','tools/stack-analyzer'],['How we research','how-we-test']].map(([name,path])=><a className={item} key={path} href={`/${path}.html`}>{name}</a>)
  const categoryMenu=<div className={`${popup} right-0 grid max-h-80 w-[min(90vw,430px)] grid-cols-2 overflow-y-auto`}>
    {categories.map(c=><button className={item} key={c} onClick={()=>browse(c,menu==='more'?query:'',menu==='more'&&savedOnly,menu!=='more')}>{c}<span className="ml-auto text-xs text-muted">{tools.filter(t=>t.category===c).length}</span></button>)}
  </div>
  const save=(t:Tool)=><button className={`rounded-lg p-1 hover:bg-[#eef3eb] hover:text-brand ${saved.includes(t.id)?'text-brand':'text-[#53625b]'}`} aria-pressed={saved.includes(t.id)} aria-label={`Save ${t.name}`} onClick={()=>setSaved(toggle(saved,t.id))}><Bookmark size={21} strokeWidth={1.75} fill={saved.includes(t.id)?'currentColor':'none'}/></button>
  const compareButton=(t:Tool)=><button disabled={compared.length>=3&&!compared.includes(t.id)} aria-pressed={compared.includes(t.id)} className="flex items-center gap-1.5 text-sm font-semibold text-muted hover:text-brand aria-pressed:text-brand" onClick={()=>setCompared(toggle(compared,t.id))}>{compared.includes(t.id)?<Check size={16}/>:<Plus size={16}/>}Compare</button>
  return <div className="min-h-screen" onClick={e=>{if(!(e.target as Element).closest('[data-menu]'))setMenu('')}}>
    <header className={`${shell} relative flex h-[74px] items-center justify-between gap-4 text-[15px] font-semibold`}>
      <a href="/" className="flex items-center gap-2 text-[28px] font-extrabold tracking-[-1.6px]"><img src="/mark.svg" alt="" className="w-11"/>ToolNest</a>
      <nav data-menu className="hidden items-center gap-8 lg:flex">
        <button className="relative after:absolute after:inset-x-0 after:-bottom-2 after:h-[3px] after:bg-accent" onClick={()=>browse()}>Explore</button>
        <div className="relative"><button onClick={()=>dropdown('cats')} className="flex items-center gap-1.5 hover:text-brand">Categories <ChevronDown size={16}/></button>{menu==='cats'&&categoryMenu}</div>
        <button className="hover:text-brand" onClick={()=>setCompare(true)}>Compare{compared.length?` (${compared.length})`:''}</button>
        <button className="hover:text-brand" onClick={()=>openBudget(compared)}>Cost calculator</button>
        <div className="relative"><button className="flex items-center gap-1.5 hover:text-brand" onClick={()=>dropdown('guides')}>Resources <ChevronDown size={16}/></button>{menu==='guides'&&<div className={`${popup} left-0 w-56`}>{resources}</div>}</div>
      </nav>
      <div className="flex items-center gap-4 sm:gap-6">
        <button aria-label="Saved tools" onClick={()=>browse(quick[0],'',true)} className="flex items-center gap-2 hover:text-brand"><Bookmark size={19}/><span className="hidden sm:inline">Saved</span>{saved.length>0&&<span>{saved.length}</span>}</button>
        <a className={`${primary} max-sm:hidden`} href="/tools/decision-engine.html">Tool finder <ArrowUpRight size={17}/></a>
        <button aria-label="Menu" data-menu className="lg:hidden" onClick={()=>dropdown('mobile')}><Menu/></button>
        {menu==='mobile'&&<div data-menu className={`${popup} top-14 right-0 w-60`}><button className={item} onClick={()=>browse()}>Explore tools</button><a className={item} href="/category/index.html">Categories</a><button className={item} onClick={()=>{setMenu('');setCompare(true)}}>Compare</button><a className={item} href="/tools/decision-engine.html">Tool finder</a><button className={item} onClick={()=>openBudget(compared)}>Cost calculator</button>{resources}</div>}
      </div>
    </header>
    <main>
      <section className="relative flex flex-col-reverse border-y border-[#dddacb] bg-[#f8f1dd]">
        <Artwork/>
        <div className={`${shell} relative py-9 max-md:pb-0 lg:py-[48px]`}>
          <h1 className="font-display text-[clamp(55px,6.55vw,96px)] leading-[.95] font-semibold tracking-[-.055em]">Find the right<br/><span className="relative">software.<svg aria-hidden="true" viewBox="0 0 355 18" className="absolute -bottom-[.03em] left-0 w-full fill-accent"><path d="M2 13Q138 -8 328 7L350 12Q175 2 4 17Z"/></svg></span></h1>
          <p className="mt-5 text-[16px] font-medium text-[#374c41] md:max-w-[48%] lg:text-[18px]">Compare {tools.length} tools, check limits, and price your shortlist.</p>
          <div className="relative mt-6 max-w-[600px] md:w-[49%]" data-menu>
            <form role="search" onSubmit={e=>{e.preventDefault();browse(quick[0],input.trim())}} className="flex h-[62px] items-center gap-3 rounded-xl border-[1.5px] border-ink bg-white py-1.5 pr-1.5 pl-4 shadow-[0_3px_0_#173c2e] focus-within:ring-2 focus-within:ring-accent">
              <Search size={22} className="shrink-0"/><input ref={search} aria-label="Search tools" type="search" placeholder="Search tools, categories, or tasks..." value={input} onChange={e=>{setInput(e.target.value);setMenu('search')}} onFocus={()=>setMenu('search')} className="min-w-0 flex-1 text-base outline-none placeholder:text-[#707972]"/>
              <button className="flex h-full items-center gap-2 rounded-lg bg-accent px-4 font-bold text-[#191d15] hover:bg-[#ff814e] sm:px-6"><span className="hidden sm:inline">Search</span><ArrowRight aria-label="Search" size={19}/></button>
            </form>
            {input&&menu==='search'&&<div className={`${popup} left-0 w-full`}>{suggestions.map(t=><button key={t.id} className={item} onClick={()=>{setMenu('');setDetail(t)}}><Logo tool={t} small/>{t.name}<span className="ml-auto text-xs text-muted">{t.category}</span></button>)}<button className={`${item} text-brand`} onClick={()=>browse(quick[0],input.trim())}>View all results <ArrowRight size={17}/></button></div>}
          </div>
          <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm"><span className="font-bold">Popular:</span>{['Notion','ChatGPT','Figma','Zapier'].map(name=><a key={name} href={`/tools/${name.toLowerCase()}.html`} className="font-medium underline decoration-[#93a097] underline-offset-4 hover:decoration-accent">{name}</a>)}</div>
        </div>
      </section>
      <section ref={results} className={`${shell} scroll-mt-5 pt-9 pb-16`} id="picker">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h2 className="flex items-center gap-3 text-[30px] font-bold tracking-[-.05em]">{savedOnly?'Saved tools':query?`Results for “${query}”`:'Explore tools'} <span aria-live="polite" className="rounded-md bg-[#edf0e7] px-2 py-1 text-sm font-semibold tracking-normal text-brand">{visible.length}</span></h2>
          <div className="flex items-center gap-2" data-menu>
            <div className="relative"><button className={control} onClick={()=>dropdown('filters')}><SlidersHorizontal size={16}/>Filters{filters.length?` (${filters.length})`:''}</button>
              {menu==='filters'&&<div className={`${popup} left-0 w-56`}>{['Free plan','Decision-ready','Sources available','Plan limits reviewed'].map(f=><label key={f} className={item}><input type="checkbox" className="accent-brand" checked={filters.includes(f)} onChange={()=>{setFilters(toggle(filters,f));setLimit(12)}}/>{f}</label>)}<button className={`${item} text-brand`} onClick={()=>setFilters([])}>Clear filters</button></div>}</div>
            <div className="relative"><button className={control} onClick={()=>dropdown('sort')}>{sort}<ChevronDown size={15}/></button>{menu==='sort'&&<div className={`${popup} right-0 w-44`}>{['Featured','A–Z','Most sources'].map(s=><button className={item} key={s} onClick={()=>{setSort(s);setMenu('')}}>{s}{sort===s&&<Check size={16}/>}</button>)}</div>}</div>
            <div className="flex h-10 items-center rounded-lg border border-line bg-white p-1">{[Grid2X2,List].map((Icon,i)=><button key={i} aria-label={i?'List view':'Grid view'} aria-pressed={list===!!i} onClick={()=>setList(!!i)} className="rounded-md px-2 py-1.5 text-muted aria-pressed:bg-ink aria-pressed:text-white"><Icon size={17}/></button>)}</div>
          </div>
        </div>
        <div className="mt-5 mb-6 flex items-center gap-2">
          <div className="flex min-w-0 gap-2 overflow-x-auto [scrollbar-width:none]">{quick.map((c,i)=>{const Icon=icons[i];return <button key={c} aria-pressed={category===c} className="flex h-10 shrink-0 items-center gap-2 rounded-full border border-line bg-white px-4 text-sm font-semibold hover:border-brand aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-white" onClick={()=>browse(c,query,savedOnly,false)}><Icon size={16}/>{c}</button>})}</div>
          <div data-menu className="relative shrink-0"><button className={`${control} rounded-full ${!quick.includes(category)?'bg-ink! text-white':''}`} onClick={()=>dropdown('more')}>{quick.includes(category)?'More':category}<ChevronDown size={15}/></button>{menu==='more'&&categoryMenu}</div>
        </div>
        {(savedOnly||query||filters.length>0||category!==quick[0])&&<button className="mb-5 flex items-center gap-2 text-sm font-semibold text-brand" onClick={()=>browse(quick[0],'',false,false)}><X size={15}/>Clear selection {filters.join(' · ')}</button>}
        <div className={`grid gap-5 ${list?'':'md:grid-cols-2 lg:grid-cols-3'}`}>
          {visible.slice(0,limit).map(t=><article key={t.id} className={`group relative flex flex-col rounded-[14px] border border-[#d8dcd2] bg-white p-[21px] shadow-[0_2px_0_#172f2410] transition hover:border-[#729184] hover:shadow-[0_3px_0_#21483525] ${list?'md:flex-row md:items-center md:gap-6':''}`}>
            <div className={`flex items-center gap-3.5 ${list?'md:w-[255px]':''}`}><Logo tool={t}/><div className="mr-auto"><h3><button className="text-[21px] leading-6 font-bold tracking-[-.035em] after:absolute after:inset-0 after:rounded-[14px] hover:text-brand" onClick={()=>setDetail(t)}>{t.name}</button></h3><span className="mt-0.5 block text-[13px] font-medium text-muted">{t.category}</span></div><div className="relative self-start">{save(t)}</div></div>
            <div className={`my-4 flex-1 text-[15px] leading-[1.5] text-[#44524b] ${list?'md:my-0':''}`}><p>{summary(t)}</p>{limits[t.id]&&<p className="mt-3 text-[13px] font-medium text-brand"><b>Free tier:</b> {limits[t.id]}</p>}</div>
            <div className={`relative flex items-center justify-between gap-3 border-t border-line pt-4 ${list?'md:border-none md:pt-0':''}`}>
              <a href={profile(t)} className="flex items-center gap-1 text-sm font-bold text-brand hover:underline">{hasFree(t)?'Free plan':t.free===false?'Paid plans':'View profile'}<ArrowUpRight size={15}/></a>
              {compareButton(t)}
            </div>
          </article>)}
        </div>
        {!visible.length&&<p className="py-12 text-center text-muted">{savedOnly&&!saved.length?'Bookmark tools to see them here.':'No matches. Try a different category or clear your filters.'}</p>}
        {visible.length>limit&&<button className={`${control} mx-auto mt-8`} onClick={()=>setLimit(limit+12)}>Load more tools <ChevronDown size={16}/></button>}
        <p className="mt-8 text-center text-sm text-muted">Plan labels reflect available catalog data. Confirm current terms with each provider. <a href="/how-we-test.html" className="text-brand">Research method</a></p>
      </section>
      <section className={`${shell} border-t border-line py-10`}>
        <h2 className="mb-6 font-display text-4xl font-semibold tracking-tight">Head to head</h2>
        <div className="grid gap-6 md:grid-cols-3">{matchups.map(([path,title,why])=><a key={path} href={`/compare/${path}.html`} className="group border-l-2 border-accent pl-5"><h3 className="flex items-center gap-2 text-lg font-bold group-hover:underline">{title}<ArrowUpRight size={18}/></h3><p className="mt-2 text-sm text-muted">{why}</p></a>)}</div>
      </section>
    </main>
    <footer className={`${shell} flex flex-wrap gap-6 border-t border-line py-10 text-sm text-muted`}><b>ToolNest</b>{['About','Contact','Editorial policy','Corrections','Affiliate disclosure','Privacy','Terms'].map(n=><a key={n} href={`/${n.toLowerCase().replace(' ','-')}.html`}>{n}</a>)}</footer>
    {selected.length>0&&!compare&&<div className="fixed inset-x-0 bottom-4 z-20 mx-auto flex w-fit items-center gap-4 rounded-2xl bg-[#0d291f] p-3 pl-5 text-sm text-white shadow-xl">{selected.length}/3 selected<button className={primary} onClick={()=>setCompare(true)}>Compare <Scale size={16}/></button><button aria-label="Clear comparison" onClick={()=>setCompared([])}><X size={18}/></button></div>}
    {budget&&<Modal title="Team cost calculator" close={()=>setBudget(null)}><Budget ids={budget}/></Modal>}
    {detail&&!budget&&<Modal title={detail.name} close={()=>setDetail(undefined)}>
      <div className="flex items-center gap-3"><Logo tool={detail}/><p className="flex-1 font-semibold text-muted">{detail.category}</p>{save(detail)}{compareButton(detail)}</div>
      <p className="my-6 text-lg">{summary(detail)}</p>{limits[detail.id]&&<p className="mb-4"><b>Free tier:</b> {limits[detail.id]}</p>}
      <p className="mb-5 rounded-xl bg-amber-50 p-4">{detail.skip}</p>
      <p className="mb-2 text-sm font-semibold">Evidence status: {detail.status}</p>
      <div className="mb-6 rounded-xl bg-[#eef3eb] p-4 text-sm leading-7"><b>Research profile</b> · {detail.sources} recorded sources<br/>Catalog check: {detail.checked || 'Not recorded'}<br/>{plans[detail.id]?<a className="font-semibold text-brand underline" href={plans[detail.id]} onClick={()=>measure('pricing_click',[detail.id])} target="_blank" rel="noreferrer">View official pricing and limits</a>:'Confirm pricing and limits with the provider.'}</div>
      <div className="flex flex-wrap items-center gap-5"><button className={control} onClick={()=>openBudget([detail.id])}>Calculate cost</button><a className={primary} href={profile(detail)}>Full profile <ArrowRight size={16}/></a>{detail.url&&<a className="flex items-center gap-1 font-semibold text-brand" href={detail.url} target="_blank" rel="noreferrer">Official site <ArrowUpRight size={16}/></a>}</div>
    </Modal>}
    {compare&&!budget&&<Modal title="Compare tools" close={()=>{setCompare(false);setPick('')}}>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 text-sm text-muted"><p>Choose up to three tools to compare fit, trade-offs, and sources.</p>
        {selected.length>0&&<button className={primary} onClick={()=>openBudget(compared)}>Compare costs</button>}
        {selected.length>1&&<button className={control} onClick={share}>Copy comparison link</button>}
        {shareFeedback&&<span className="break-all select-all" role="status">{shareFeedback}</span>}
      </div>
      {selected.length>0&&<div className="mb-5 overflow-x-auto"><div className="grid gap-3" style={{gridTemplateColumns:`repeat(${selected.length},minmax(165px,1fr))`}}>{selected.map(t=><div key={t.id} className="rounded-xl bg-[#eef3eb] p-3 text-sm"><div className="mb-3 flex items-center justify-between"><Logo tool={t} small/><button aria-label={`Remove ${t.name}`} onClick={()=>setCompared(toggle(compared,t.id))}><X size={16}/></button></div><a className="font-bold text-brand underline" href={profile(t)}>{t.name}</a><p className="my-3">{t.category} · {hasFree(t)?'Free plan':t.free===false?'Paid':'Pricing unknown'}</p>{limits[t.id]&&<p className="mb-3">{limits[t.id]} · <a className="underline" href={plans[t.id]} target="_blank" rel="noreferrer">Source</a></p>}<b>Workflow</b><p className="my-2">{copy[t.id]||t.summary||'Not assessed'}</p><b>Trade-offs</b><p className="my-2">{t.skip}</p>{t.sources} recorded sources</div>)}</div></div>}
      {selected.length<3&&<><input aria-label="Find a tool to compare" placeholder="Search tools to add" className="w-full rounded-xl border border-line p-3" value={pick} onChange={e=>setPick(e.target.value)}/><div className="mt-2 max-h-56 overflow-auto">{choices.map(t=><button className={item} key={t.id} onClick={()=>{setCompared([...compared,t.id]);setPick('')}}><Logo tool={t} small/>{t.name}<Plus size={18} className="ml-auto"/></button>)}{!choices.length&&'No matches'}</div></>}
    </Modal>}
  </div>
}
