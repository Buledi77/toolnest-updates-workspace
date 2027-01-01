import {useEffect, useRef, useState} from 'react'
import {ArrowRight, ArrowUpRight, Bookmark, ChevronDown, CodeXml, Grid2X2, Layers, List, Megaphone, Menu, Palette, Plus, Scale, Search, SlidersHorizontal, Sparkles, X, Zap, ChartNoAxesCombined, Check, ArrowDownUp} from 'lucide-react'
import catalog from './catalog.json'
import Artwork from './Artwork'

type Tool = (typeof catalog)[number]
const featured = ['notion','figma','chatgpt','canva','claude','zapier','framer','perplexity','asana','cursor','hubspot','grammarly']
const copy:Record<string,string> = {
  notion:'Organize notes, manage projects, and build a shared knowledge base in one workspace.',
  figma:'Design interfaces, build prototypes, and collaborate with your team in real time.',
  chatgpt:'An AI assistant for writing, brainstorming, coding, and everyday problem-solving.',
  canva:'Create presentations, social posts, and branded graphics with a drag-and-drop editor.',
  claude:'Analyze long documents, write content, and work through complex questions with AI.',
  zapier:'Connect your favorite apps and automate repetitive tasks without writing code.',
  cursor:'Write, edit, and understand code with AI assistance in your editor.',
}
const plans: Record<string, string> = {
  notion:'https://www.notion.com/pricing', figma:'https://www.figma.com/pricing/',
  chatgpt:'https://chatgpt.com/pricing/', claude:'https://claude.com/pricing'
}
const tools = [...catalog].sort((a,b)=> (featured.includes(a.id)?featured.indexOf(a.id):100) - (featured.includes(b.id)?featured.indexOf(b.id):100))
const categories = [...new Set(tools.map(t=>t.category))].sort()
const quick = ['All tools','AI Assistants','Productivity','Design','Marketing','Development','Sales','Automation']
const icons = [Grid2X2,Sparkles,Layers,Palette,Megaphone,CodeXml,ChartNoAxesCombined,Zap]
const shell = 'mx-auto w-[91%] max-w-[1224px]'
const control = 'flex items-center justify-center gap-2 rounded-xl border border-line bg-white px-4 h-10 text-sm font-semibold hover:border-brand hover:text-brand'
const primary = 'inline-flex items-center justify-center gap-2 rounded-xl bg-brand px-5 py-3 text-sm font-bold text-white hover:bg-[#5531cb]'
const hasFree = (t:Tool)=>!!plans[t.id] || t.free===true
const summary = (t:Tool)=>copy[t.id]||t.summary
const profile = (t:Tool)=>`/tools/${t.id}.html`
function Logo({tool,small=false}:{tool:Tool,small?:boolean}){
  const [error,setError]=useState(false)
  const size=small?'size-7':'size-12'
  return tool.logo&&!error?<img alt="" src={tool.logo} onError={()=>setError(true)} className={`${size} rounded-[11px] object-contain`}/>:<span className={`${size} grid place-items-center rounded-xl bg-violet-100 font-bold text-brand`}>{tool.name[0]}</span>
}
function load(key:string):string[]{
  try{return JSON.parse(localStorage.getItem(key)||'[]').filter((id:string)=>tools.some(t=>t.id===id))}catch{return []}
}
function matches(t:Tool,q:string){
  const text=[t.name,t.category,t.id,copy[t.id],t.summary,hasFree(t)?'free':''].join(' ').toLowerCase()
  return q.toLowerCase().trim().split(/\s+/).every(word=>text.includes(word))
}
function Modal({title,close,children}:{title:string,close:()=>void,children:React.ReactNode}){
  const ref=useRef<HTMLDialogElement>(null)
  useEffect(()=>{const node=ref.current!; node.showModal();return ()=>node.close()},[])
  return <dialog ref={ref} aria-label={title} onCancel={close} onClick={e=>{if(e.target===ref.current)close()}} className="w-[94vw] max-w-2xl rounded-3xl text-inherit backdrop:bg-black/35">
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
  const [compared,setCompared]=useState(()=>load('tn-compare'))
  const [savedOnly,setSavedOnly]=useState(false)
  const [detail,setDetail]=useState<Tool>()
  const [compare,setCompare]=useState(false)
  const [pick,setPick]=useState('')
  const results=useRef<HTMLElement>(null)
  const search=useRef<HTMLInputElement>(null)
  useEffect(()=>{
    function esc(e:KeyboardEvent){
      if(e.key==='Escape')setMenu('')
      if(e.key==='/'&&!['INPUT','TEXTAREA'].includes((e.target as HTMLElement).tagName)&&!detail&&!compare){e.preventDefault();search.current?.focus()}
    }
    document.addEventListener('keydown',esc)
    return ()=>document.removeEventListener('keydown',esc)
  },[detail,compare])
  useEffect(()=>{
    try{localStorage.setItem('tn-saved',JSON.stringify(saved));localStorage.setItem('tn-compare',JSON.stringify(compared))}catch{/* Session-only in private browsers */}
  },[saved,compared])
  function browse(cat=quick[0],term='',only=false,scroll=true){
    setCategory(cat); setQuery(term); setInput(term); setLimit(12); setMenu('');setSavedOnly(only);setFilters([])
    const url=new URL(location.href)
    url.search='';url.hash=''
    if(term)url.searchParams.set('q',term)
    if(cat!==quick[0])url.searchParams.set('cat',cat)
    history.replaceState(null,'',url)
    if(scroll)results.current?.scrollIntoView({behavior:'smooth'})
  }
  function toggle(ids:string[],id:string){return ids.includes(id)?ids.filter(i=>i!==id):[...ids,id]}
  const selected=compared.map(id=>tools.find(t=>t.id===id)!)
  const choices=tools.filter(t=>matches(t,pick)&&!compared.includes(t.id))
  const suggestions=tools.filter(t=>matches(t,input)).sort((a,b)=>Number(b.name.toLowerCase().startsWith(input.toLowerCase()))-Number(a.name.toLowerCase().startsWith(input.toLowerCase()))).slice(0,5)
  const visible=tools.filter(t=>(!savedOnly||saved.includes(t.id))&&(category===quick[0]||category===t.category)&&matches(t,query)&&
    (!filters.includes('Free plan')||hasFree(t))&&(!filters.includes('Decision-ready')||t.status==='Decision-ready')&&(!filters.includes('Sources available')||t.sources>0))
  if(sort==='A–Z')visible.sort((a,b)=>a.name.localeCompare(b.name))
  if(sort==='Most sources')visible.sort((a,b)=>b.sources-a.sources)
  function dropdown(name:string){setMenu(menu===name?'':name)}
  const popup='absolute z-40 mt-2 rounded-2xl border border-line bg-white p-2 shadow-xl shadow-indigo-950/10'
  const item='flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium hover:bg-violet-50 hover:text-brand'
  const categoryMenu=<div className={`${popup} right-0 grid max-h-80 w-[min(90vw,430px)] grid-cols-2 overflow-y-auto`}>
    {categories.map(c=><button className={item} key={c} onClick={()=>browse(c)}>{c}<span className="ml-auto text-xs text-muted">{tools.filter(t=>t.category===c).length}</span></button>)}
  </div>
  const save=(t:Tool)=><button className={`rounded-lg p-1 hover:bg-violet-50 hover:text-brand ${saved.includes(t.id)?'text-brand':'text-[#818295]'}`} aria-pressed={saved.includes(t.id)} aria-label={`Save ${t.name}`} onClick={()=>setSaved(toggle(saved,t.id))}><Bookmark size={21} strokeWidth={1.75} fill={saved.includes(t.id)?'currentColor':'none'}/></button>
  const compareButton=(t:Tool)=><button disabled={compared.length>=3&&!compared.includes(t.id)} aria-pressed={compared.includes(t.id)} className="flex items-center gap-1.5 text-[13px] font-semibold text-muted hover:text-brand aria-pressed:text-brand" onClick={()=>setCompared(toggle(compared,t.id))}>{compared.includes(t.id)?<Check size={16}/>:<Plus size={16}/>}Compare</button>
  return <div className="min-h-screen" onClick={e=>{if(!(e.target as Element).closest('[data-menu]'))setMenu('')}}>
    <header className={`${shell} relative flex h-[74px] items-center justify-between gap-4 text-[15px] font-semibold`}>
      <a href="/" className="flex items-center gap-2 text-[26px] font-extrabold tracking-[-1.35px]"><img src="/mark.svg" alt="" className="size-9"/>ToolNest</a>
      <nav data-menu className="hidden items-center gap-8 lg:flex">
        <button className="text-brand" onClick={()=>browse()}>Explore tools</button>
        <div className="relative"><button onClick={()=>dropdown('cats')} className="flex items-center gap-1.5 hover:text-brand">Categories <ChevronDown size={16}/></button>{menu==='cats'&&categoryMenu}</div>
        <button className="hover:text-brand" onClick={()=>setCompare(true)}>Compare{compared.length?` (${compared.length})`:''}</button>
        <div className="relative"><button className="flex items-center gap-1.5 hover:text-brand" onClick={()=>dropdown('guides')}>Resources <ChevronDown size={16}/></button>{menu==='guides'&&<div className={`${popup} left-0 w-56`}>{[['Buying guides','best/index'],['Comparisons','compare/index'],['Alternatives','alternatives/index'],['Workflow explorer','tools/workflow-explorer'],['Stack analyzer','tools/stack-analyzer'],['How we research','how-we-test']].map(([name,path])=><a className={item} key={path} href={`/${path}.html`}>{name}</a>)}</div>}</div>
      </nav>
      <div className="flex items-center gap-3 sm:gap-6">
        <button aria-label="Saved tools" onClick={()=>browse(quick[0],'',true)} className="flex items-center gap-2 hover:text-brand"><Bookmark size={19}/><span className="hidden sm:inline">Saved</span>{saved.length>0&&<span>{saved.length}</span>}</button>
        <a className={`${primary} max-sm:px-3`} href="/tools/decision-engine.html"><Sparkles size={17}/>Tool finder</a>
        <button aria-label="Menu" data-menu className="lg:hidden" onClick={()=>dropdown('mobile')}><Menu/></button>
        {menu==='mobile'&&<div data-menu className={`${popup} top-14 right-0 w-56`}><button className={item} onClick={()=>browse()}>Explore tools</button><a className={item} href="/category/index.html">Categories</a><button className={item} onClick={()=>{setMenu('');setCompare(true)}}>Compare</button><a href="/best/index.html" className={item}>Buying guides</a><a href="/alternatives/index.html" className={item}>Alternatives</a></div>}
      </div>
    </header>
    <main>
      <section className="relative border-y border-[#e8e4fc] bg-[#f3f0ff] text-center">
        <div className="absolute inset-0 bg-[radial-gradient(#c8bbf7_1px,transparent_1px)] bg-size-[18px_18px] opacity-60 [mask-image:linear-gradient(to_right,black,transparent_30%,transparent_70%,black)]"/>
        <Artwork/><Artwork right/>
        <div className="relative mx-auto w-[92%] max-w-[820px] py-12 sm:py-[65px]">
          <h1 className="text-[clamp(40px,4.4vw,68px)] leading-[1.09] font-extrabold tracking-[-.056em]">Find your next <span className="whitespace-nowrap text-brand">favorite tool.</span></h1>
          <p className="mx-auto mt-4 text-base text-[#57546b] sm:text-[19px]">Compare {tools.length} software profiles across {categories.length} categories by fit, pricing, and trade-offs.</p>
          <div className="relative mx-auto mt-8 max-w-[650px] lg:w-[60vw]" data-menu>
            <form onSubmit={e=>{e.preventDefault();browse(quick[0],input.trim())}} className="flex h-16 items-center gap-3 rounded-[18px] border border-[#d8d1f4] bg-white py-2 pr-2 pl-5 shadow-[0_5px_16px_#503d9614,0_2px_3px_#503d960a] sm:h-[70px]">
              <Search size={23} className="shrink-0 text-[#77778c]"/><input ref={search} aria-label="Search tools" type="search" placeholder="Search tools, categories, or use cases..." value={input} onChange={e=>{setInput(e.target.value);setMenu('search')}} onFocus={()=>setMenu('search')} className="min-w-0 flex-1 text-[15px] placeholder:text-[#85859a] focus-visible:outline-none sm:text-[17px]"/>
              <button className={`${primary} h-full sm:px-7 sm:text-base`}>Search</button>
            </form>
            {input&&menu==='search'&&<div className={`${popup} left-0 w-full`}>{suggestions.map(t=><button key={t.id} className={item} onClick={()=>{setMenu('');setDetail(t)}}><Logo tool={t} small/>{t.name}<span className="ml-auto text-xs text-muted">{t.category}</span></button>)}<button className={`${item} text-brand`} onClick={()=>browse(quick[0],input)}>See results for “{input}” <ArrowRight size={16}/></button></div>}
          </div>
          <div className="mt-5 flex flex-wrap items-center justify-center gap-x-4 gap-y-2 text-sm"><span className="text-muted">Popular:</span>{['ChatGPT','Notion','Figma','Canva'].map(name=><button key={name} onClick={()=>setDetail(tools.find(t=>t.name===name))} className="font-semibold text-[#514572] hover:text-brand hover:underline">{name}</button>)}</div>
        </div>
      </section>
      <section ref={results} className={`${shell} scroll-mt-4 pt-10 pb-20 sm:pt-12`} id="picker">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3"><h2 className="text-[29px] font-bold tracking-[-.045em] sm:text-[32px]">{savedOnly?'Saved tools':query?`Results for “${query}”`:'Explore tools'}</h2><span className="rounded-lg bg-[#f1edff] px-2.5 py-1 text-sm font-bold text-brand">{visible.length}</span></div>
          <div className="flex items-center gap-2.5" data-menu>
            <div className="relative"><button className={control} onClick={()=>dropdown('filters')}><SlidersHorizontal size={16}/>Filters{filters.length?` (${filters.length})`:''}</button>
              {menu==='filters'&&<div className={`${popup} left-0 w-56`}>{['Free plan','Decision-ready','Sources available'].map(f=><label key={f} className={item}><input type="checkbox" className="accent-brand" checked={filters.includes(f)} onChange={()=>{setFilters(toggle(filters,f));setLimit(12)}}/>{f}</label>)}<button className={`${item} text-brand`} onClick={()=>setFilters([])}>Clear filters</button></div>}</div>
            <div className="relative"><button className={control} onClick={()=>dropdown('sort')}><ArrowDownUp size={16}/>{sort}<ChevronDown size={15}/></button>{menu==='sort'&&<div className={`${popup} right-0 w-44`}>{['Featured','A–Z','Most sources'].map(s=><button className={item} key={s} onClick={()=>{setSort(s);setMenu('')}}>{s}{sort===s&&<Check size={16}/>}</button>)}</div>}</div>
            <div className="flex h-10 items-center rounded-xl border border-line p-1">{[Grid2X2,List].map((Icon,i)=><button key={i} aria-label={i?'List view':'Grid view'} aria-pressed={list===!!i} onClick={()=>setList(!!i)} className="rounded-lg px-2 py-1.5 text-muted aria-pressed:bg-[#eee9ff] aria-pressed:text-brand"><Icon size={18}/></button>)}</div>
          </div>
        </div>
        <div className="mt-6 mb-6 flex items-center gap-2.5">
          <div className="flex min-w-0 gap-2.5 overflow-x-auto [scrollbar-width:none]">{quick.map((c,i)=>{const Icon=icons[i];return <button key={c} aria-pressed={category===c} className="flex h-[41px] shrink-0 items-center gap-2 rounded-full border border-line px-4 text-[14px] font-semibold text-[#515166] hover:border-brand aria-pressed:border-[#201e32] aria-pressed:bg-[#201e32] aria-pressed:text-white" onClick={()=>{setCategory(c);setLimit(12);setMenu('');const u=new URL(location.href);u.searchParams.set('cat',c);history.replaceState(null,'',u)}}><Icon size={16}/>{c}</button>})}</div>
          <div data-menu className="relative shrink-0"><button className={`${control} rounded-full ${!quick.includes(category)?'bg-violet-100 text-brand':''}`} onClick={()=>dropdown('more')}>{quick.includes(category)?'More':category}<ChevronDown size={15}/></button>{menu==='more'&&categoryMenu}</div>
        </div>
        {(savedOnly||query||filters.length>0||category!==quick[0])&&<button className="mb-5 flex items-center gap-2 text-sm font-semibold text-brand" onClick={()=>browse(quick[0],'',false,false)}><X size={15}/>Clear selection</button>}
        <div className={`grid gap-5 ${list?'':'md:grid-cols-2 lg:grid-cols-3'}`}>
          {visible.slice(0,limit).map(t=><article key={t.id} className={`group relative flex flex-col rounded-[19px] border border-line bg-white p-[22px] shadow-[0_2px_4px_#17104205] transition hover:border-[#beb1f9] hover:shadow-lg hover:shadow-violet-100/50 ${list?'md:flex-row md:items-center md:gap-6':''}`}>
            <div className={`flex items-start gap-3.5 ${list?'md:w-[265px]':''}`}><Logo tool={t}/><div className="mr-auto"><h3><button className="text-xl leading-6 font-bold tracking-[-.035em] after:absolute after:inset-0 after:rounded-[19px] hover:text-brand" onClick={()=>setDetail(t)}>{t.name}</button></h3><span className="mt-1 block text-[13px] font-medium text-muted">{t.category}</span></div><div className="relative">{save(t)}</div></div>
            <p className={`my-4 flex-1 text-[15px] leading-[1.55] text-[#56566b] ${list?'md:my-0':''}`}>{summary(t)}</p>
            <div className={`relative flex items-center justify-between gap-3 border-t border-[#efeff4] pt-4 ${list?'md:border-none md:pt-0':''}`}>
              <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${hasFree(t)?'bg-[#e8f9ef] text-[#12754c]':'bg-gray-100 text-muted'}`}><span className="size-1.5 rounded-full bg-current"/>{hasFree(t)?'Free plan':t.free===false?'Paid':'Check pricing'}</span>
              {compareButton(t)}
            </div>
          </article>)}
        </div>
        {!visible.length&&<p className="py-12 text-center text-muted">{savedOnly&&!saved.length?'Bookmark tools to see them here.':'No matches. Try a different category or clear your filters.'}</p>}
        {visible.length>limit&&<button className={`${control} mx-auto mt-8`} onClick={()=>setLimit(limit+12)}>Load more tools <ChevronDown size={16}/></button>}
        <p className="mt-8 text-center text-sm text-muted">Plan labels reflect available catalog data. Confirm current terms with each provider. <a href="/how-we-test.html" className="text-brand">Research method</a></p>
      </section>
    </main>
    <footer className={`${shell} flex flex-wrap gap-6 border-t border-line py-10 text-sm text-muted`}><b>ToolNest</b>{['About','Contact','Editorial policy','Corrections','Affiliate disclosure','Privacy','Terms'].map(n=><a key={n} href={`/${n.toLowerCase().replace(' ','-')}.html`}>{n}</a>)}</footer>
    {selected.length>0&&!compare&&<div className="fixed inset-x-0 bottom-4 z-20 mx-auto flex w-fit items-center gap-4 rounded-2xl bg-[#201e32] p-3 pl-5 text-sm text-white shadow-xl">{selected.length}/3 selected<button className={primary} onClick={()=>setCompare(true)}>Compare <Scale size={16}/></button><button aria-label="Clear comparison" onClick={()=>setCompared([])}><X size={18}/></button></div>}
    {detail&&<Modal title={detail.name} close={()=>setDetail(undefined)}>
      <div className="flex items-center gap-3"><Logo tool={detail}/><p className="flex-1 font-semibold text-muted">{detail.category}</p>{save(detail)}{compareButton(detail)}</div>
      <p className="my-6 text-lg">{summary(detail)}</p>
      <p className="mb-5 rounded-xl bg-amber-50 p-4">{detail.skip}</p>
      <p className="mb-2 text-sm font-semibold">Evidence status: {detail.status}</p>
      <div className="mb-6 rounded-xl bg-violet-50 p-4 text-sm leading-7"><b>{detail.researched?'Research profile':'Catalog listing'}</b> · {detail.sources} recorded sources<br/>Catalog check: {detail.checked || 'Not recorded'}<br/>{plans[detail.id]?<a className="font-semibold text-brand underline" href={plans[detail.id]} target="_blank" rel="noreferrer">Free plan · View official pricing</a>:'Confirm pricing and limits with the provider.'}</div>
      <div className="flex flex-wrap items-center gap-5"><a className={primary} href={profile(detail)}>Full profile <ArrowRight size={16}/></a>{detail.url&&<a className="flex items-center gap-1 font-semibold text-brand" href={detail.url} target="_blank" rel="noreferrer">Official site <ArrowUpRight size={16}/></a>}</div>
    </Modal>}
    {compare&&<Modal title="Compare tools" close={()=>{setCompare(false);setPick('')}}>
      <p className="mb-4 text-sm text-muted">Choose up to three tools to compare fit, trade-offs, and sources.</p>
      {selected.length>0&&<div className="mb-5 overflow-x-auto"><div className="grid gap-3" style={{gridTemplateColumns:`repeat(${selected.length},minmax(165px,1fr))`}}>{selected.map(t=><div key={t.id} className="rounded-xl bg-violet-50 p-3 text-sm"><div className="mb-3 flex items-center justify-between"><Logo tool={t} small/><button aria-label={`Remove ${t.name}`} onClick={()=>setCompared(toggle(compared,t.id))}><X size={16}/></button></div><a className="font-bold text-brand underline" href={profile(t)}>{t.name}</a><p className="my-3">{t.category} · {hasFree(t)?'Free plan':t.free===false?'Paid':'Pricing unknown'}</p><b>Workflow</b><p className="my-2">{copy[t.id]||t.summary||'Not assessed'}</p><b>Trade-offs</b><p className="my-2">{t.skip}</p>{t.sources} recorded sources</div>)}</div></div>}
      {selected.length<3&&<><input aria-label="Find a tool to compare" placeholder="Search tools to add" className="w-full rounded-xl border border-line p-3" value={pick} onChange={e=>setPick(e.target.value)}/><div className="mt-2 max-h-56 overflow-auto">{choices.slice(0,25).map(t=><button className={item} key={t.id} onClick={()=>{setCompared([...compared,t.id]);setPick('')}}><Logo tool={t} small/>{t.name}<Plus size={18} className="ml-auto"/></button>)}{!choices.length&&'No matches'}</div></>}
    </Modal>}
  </div>
}
