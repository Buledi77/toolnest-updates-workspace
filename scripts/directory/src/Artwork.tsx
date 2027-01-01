// A two-colour woodcut. Seeded ridgelines and tree silhouettes stay fixed on rerender.
import {memo} from 'react'
const ink='#163f34', paper='#faf7ec'
let seed=617
const rand=()=> (seed=seed*16807%2147483647)/2147483647
function pine(){
  let d='M-1 0 L0 -100 L1 0Z'
  for(let i=0;i<48;i++){
    const y=i*1.7, w=(2+y*.23)*(.48+rand()*.65)*(i%2?1:-1)
    d+=`M0 ${y-100}l${w*.6} ${Math.abs(w)*.72}l${w*.4} ${rand()*4}l${-w*.48} -1l${w*.22} 3L0 ${y-94}Z`
  }
  return d
}
const trees=[pine(),pine(),pine()]
function forest(start:number,end:number,base:number,h:number,amplitude:number,step:number){
  const outline=[], shapes=[]
  for(let x=start;x<=end;x+=step){
    const y=base+Math.sin(x/57)*amplitude+Math.cos(x/25)*amplitude*.38+rand()*4
    outline.push(`${x},${y}`)
    shapes.push(<use key={x} href={`#pine${Math.floor(rand()*3)}`} transform={`translate(${x} ${y+4}) scale(${h*(.28+rand()*.95)/100})`}/>)
  }
  return <><polygon points={`${start},450 ${outline.join(' ')} ${end},450`}/>{shapes}</>
}
const far=forest(0,940,288,22,14,4), near=forest(0,940,345,54,26,7)
const rocks=Array.from({length:290},(_,i)=>{
  const x=rand()*930,y=rand()*185+92
  return <path key={i} d={`M${x} ${y}l${-rand()*22} ${rand()*27}`} stroke={ink} strokeWidth={rand()*1.4+.35}/>
})
const grass=Array.from({length:250},(_,i)=>{
  const x=rand()*910,y=rand()*105+319
  return <path key={i} d={`M${x} ${y}l${-rand()*17} ${rand()*3}`} stroke={ink} strokeWidth={rand()+.35}/>
})
export default memo(function Artwork(){
 return <svg viewBox="0 0 920 420" preserveAspectRatio="none" aria-hidden="true" className="pointer-events-none absolute right-0 bottom-0 h-full w-[62%] max-lg:w-[58%] max-md:relative max-md:h-auto max-md:w-full">
  <defs>
   {trees.map((d,i)=><path key={i} id={`pine${i}`} d={d}/>)}
   <linearGradient id="fade"><stop stopColor="white" stopOpacity="0"/><stop offset=".23" stopColor="white"/></linearGradient>
   <mask id="edge"><rect width="920" height="420" fill="url(#fade)"/></mask>
   <pattern id="etch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(34)"><path d="M0 0V4" stroke={ink} strokeWidth="1.6"/></pattern>
   <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".63" numOctaves="3" stitchTiles="stitch"/></filter>
   <path id="ridge" d="M0 316L114 276 149 247 166 248 201 223 213 226 247 193 264 201 303 173 318 177 347 150 373 166 383 163 415 190 450 158 472 143 482 146 524 109 540 116 552 108 565 120 578 115 615 152 628 153 650 181 679 164 710 190 752 174 784 192 821 153 873 195 920 139V420H0Z"/>
   <clipPath id="snow"><use href="#ridge"/></clipPath>
  </defs>
  <g mask="url(#edge)">
   <circle cx="638" cy="140" r="99" fill="#f46a32"/>
   <g fill={paper} stroke="#b2b9a4" strokeWidth=".85" strokeLinejoin="round">
    <path d="M386 80h93q14-6 29-4 15-14 37-8 16-3 30 6l33 2-68 1-17 5zM707 117l42-6q8-9 22-5 20-13 38 1l38 4-66 1-15 5zM139 166l98-7q17-14 34-4l47 4-77 4z"/>
   </g>
   <path fill="#c3ccbc" d="M0 322L160 224l28 4 68-47 33 14 66-30 27 9 69-48 75 49 93 19 63-58 27 18 35-31 30 15 33-20 113 57v230H0Z"/>
   <use href="#ridge" fill={paper} stroke={ink} strokeWidth="1.4"/>
   <g clipPath="url(#snow)">
    <path fill="url(#etch)" d="M82 310l164-120-24 40 124-80-39 60 111-21 108-81-3 48 32-45 86 98 94-31 80 18 93-47v203H82Z"/>
    {rocks}
    <path fill={ink} d="M243 189l28 19-20-3 22 18-31-9 10 14-22 15 14-34-21 12zM346 148l34 19 9 21 27 4-38 22-40 13 31-29-18 4 15-17-13-16-7 19-19 10 16-31-24 15zM523 107l19 8-9 24-20 18 13-25-44 37 16-26-43 30-36 39 35-51zM551 106l25 11 28 18 47 46-15 10-19-9-21 12 17 1-43 27-47 10 49-41-28 9 24-26-13-24-18 22 9-38zM680 161l26 25-13-5 15 26-36-22 3 16-36 12zM821 149l36 29 49-43 4 148-105-26-44 13 70-63-41 7 37-25z"/>
    <path fill={paper} d="M552 114l24 18 19 35-18-20 5 17-26-29zM522 118l-14 25-60 52 18-27 25-16-9 13zM342 164l-40 56 24-15-3 8 20-20-14 7zM608 154l40 29-26-10 9 11zM472 170l-59 73 73-58-23 9z"/>
   </g>
   <path fill="#769183" d="M0 364l132-88 115-21 93-27 38 4 103 30 55-19 78-33 88 2 68-21 52-5 98-54v288H0Z"/>
   <path fill="url(#etch)" d="M69 330l210-81 88-21 103 42 144-60 80 6-306 112z"/>
   <g fill="#426a58">{far}</g>
   <path fill="#e3e2c7" d="M0 362Q172 261 308 279T530 308Q655 267 920 257V420H0Z"/>
   <g fill={ink}>{near}</g>
   <path fill="#adbb93" d="M0 392Q246 294 386 323T582 346Q716 326 920 304V420H0Z"/>
   {grass}
   <path fill={paper} d="M505 342q144 4 16 22T478 420H344q-7-37 131-54t30-24Z"/>
   <g fill={ink}>
    <path d="M0 420v-24q109-52 214-21l118 45zm552 0q131-68 224-64l144-42v106z"/>
    {[[233,381,1],[263,388,.65],[192,390,1.41],[138,400,.84],[767,369,1.57],[830,361,2.55],[879,380,1.96],[920,379,3.52],[730,375,.91],[303,400,.47]].map(([x,y,s])=><use key={x} href="#pine1" transform={`translate(${x} ${y}) scale(${s})`}/>)}
    <path d="M321 88q12-2 22 7 4-10 19-15-14 8-18 21-8-9-23-13M375 109q9-3 15 3 4-7 14-8-9 5-13 13-5-7-16-8M391 65q9-2 15 3 4-6 12-7-7 4-12 10z"/>
   </g>
   <g transform="translate(638 252)" stroke={ink} strokeLinejoin="round" strokeWidth="2.5" fill={ink}>
    <path d="M-6 54l4 28-6 28-10 6H-4L6 86l4-12 8 35-3 4h12L19 76l-1-25z"/>
    <path d="M0 9q-10-3-8-14l-6-1 12-8 10 7-2 9 5 7z"/><path d="M-10-7l5-8 10 1 5 8z" fill="#fb6928"/>
    <path d="M-2 5q-12 10-12 26l-8 15 6 5 10-11-4 21 28 1 6-45L10 5Z" fill="#f57939"/>
    <rect x="2" y="9" width="26" height="41" rx="7"/><rect x="4" y="12" width="22" height="25" rx="6" fill="#ef5c23"/><path d="M6 21h18M16 20v6M-20 46l-12 71"/>
   </g>
   <rect width="920" height="420" filter="url(#grain)" opacity=".24" style={{mixBlendMode:'multiply'}}/>
  </g>
 </svg>
})
