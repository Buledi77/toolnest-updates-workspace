import {useState} from 'react'
import {Download,ExternalLink,Plus,X} from 'lucide-react'
import rates from './rates.json'
import catalog from './catalog.json'

const products=[...catalog].sort((a,b)=>a.name.localeCompare(b.name))
const prices:Record<string,typeof rates.asana>=rates
function quote(id:string){return {id,rate:prices[id]?.amount.toString()??'',setup:'0',account:id==='zapier'}}
const usd=(amount:number)=>amount.toLocaleString('en-US',{style:'currency',currency:'USD'})
const field='mt-1 h-10 w-full rounded-lg border border-line bg-white px-2 text-base font-medium text-ink'
const action='inline-flex items-center justify-center gap-2 rounded-lg border border-line px-3 py-2 text-sm font-semibold hover:border-brand'
export default function Budget({ids}:{ids:string[]}){
  const [rows,setRows]=useState(()=>(ids.length?ids:['asana','clickup','notion']).map(quote))
  const [size,setSize]=useState('10')
  const [current,setCurrent]=useState('')
  const [next,setNext]=useState('')
  const choices=products.filter(t=>!rows.some(row=>row.id===t.id))
  const update=(id:string,patch:Partial<ReturnType<typeof quote>>)=>setRows(rows.map(r=>r.id===id?{...r,...patch}:r))
  const totals=rows.map(r=>{
    const count=r.account?1:Number(size)
    const valid=r.rate!==''&&r.setup!==''&&+r.setup>=0&&+r.rate>=0&&Number.isInteger(count)&&count>=1&&count<=100000
    const monthly=Math.round(+r.rate*100)*count/100
    const year=monthly*12+Number(r.setup)
    return {...r,valid:valid&&Number.isFinite(year),monthly,year,count,name:products.find(t=>t.id===r.id)!.name}
  })
  function download(){
    const entries=[['Product','Billing units','USD per unit per month','One-time USD','Monthly USD','First year USD','Source or starting reference'],...totals.map(r=>[r.name,r.count,r.rate,r.setup,r.monthly.toFixed(2),r.year.toFixed(2),prices[r.id]?.url??'User quote'])]
    const text=entries.map(row=>row.map(value=>'"'+String(value).replace(/"/g,'""')+'"').join(',')).join('\r\n')
    const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([text],{type:'text/csv'}));link.download='toolnest-budget.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
  }
  return <div className="text-sm">
    <p className="mb-5 text-muted">Compare alternatives over 12 months. Edit rates to match your quote and include migration or training costs.</p>
    <div className="mb-4 grid grid-cols-2 gap-4 font-semibold"><label>Paid seats<input type="number" min="1" max="100000" className={field} value={size} onChange={e=>setSize(e.target.value)}/></label><label>Current spend ($/mo)<input type="number" min="0" step="0.01" placeholder="Optional" className={field} value={current} onChange={e=>setCurrent(e.target.value)}/></label></div>
    {totals.map(r=>{
      const source=prices[r.id], difference=Math.round((Number(current)*12-r.year)*100)/100
      return <section key={r.id} className="mb-3 rounded-xl border border-line bg-[#f6f7f2] p-4">
        <div className="flex flex-wrap items-center gap-2"><h3 className="text-lg font-bold">{r.name}</h3>{source&&<a className="flex items-center gap-1 underline" target="_blank" rel="noreferrer" href={source.url}>{source.plan} pricing <ExternalLink size={13}/></a>}<button className="ml-auto" aria-label={`Remove ${r.name}`} onClick={()=>setRows(rows.filter(t=>t.id!==r.id))}><X size={18}/></button></div>
        <p className="my-2 text-xs text-muted">{source?`${usd(source.amount)} reference. ${source.note}`:'No preset price. Enter your own monthly quote.'}</p>
        <div className="grid grid-cols-2 gap-3 font-semibold sm:grid-cols-3"><label>Billing basis<select value={r.account?'account':'seat'} className={field} onChange={e=>update(r.id,{account:e.target.value==='account'})}><option value="seat">Per seat</option><option value="account">Flat fee</option></select></label>
          <label>Rate ($/mo)<input type="number" min="0" step="0.01" placeholder="Enter rate" className={field} value={r.rate} onChange={e=>update(r.id,{rate:e.target.value})}/></label>
          <label>One-time ($)<input type="number" min="0" step="0.01" className={field} value={r.setup} onChange={e=>update(r.id,{setup:e.target.value})}/></label>
        </div>
        <div aria-live="polite" className="mt-3 flex flex-wrap items-baseline gap-x-5 gap-y-1 text-brand">{r.valid?<><b className="text-lg">{usd(r.year)} first year</b><span>{usd(r.monthly)}/mo</span>{current!==''&&+current>=0&&<b>{usd(Math.abs(difference))} {difference>=0?'saved':'extra'} vs current</b>}</>:<span>Enter a valid seat count, rate and one-time cost.</span>}</div>
      </section>
    })}
    <div className="flex flex-wrap items-end gap-2">{rows.length<3&&<><select className={`${field} max-w-52`} aria-label="Add software" value={next} onChange={e=>setNext(e.target.value)}><option value="">Choose software</option>{choices.map(t=><option key={t.id} value={t.id}>{t.name}</option>)}</select><button disabled={!next} className={action} onClick={()=>{setRows([...rows,quote(next)]);setNext('')}}><Plus size={16}/>Add</button></>}
      <button disabled={!rows.length||totals.some(t=>!t.valid)} className={`${action} ml-auto bg-ink text-white`} onClick={download}><Download size={16}/>Export CSV</button>
    </div>
    <p className="mt-4 text-xs leading-5 text-muted">Estimates in USD before taxes, add-ons and overages. First year = monthly rate × billing units × 12 + one-time cost. Rates are snapshots, not live quotes. Export before closing to keep your numbers.</p>
  </div>
}
