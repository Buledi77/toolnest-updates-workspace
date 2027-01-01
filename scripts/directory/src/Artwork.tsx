export default function Artwork({right=false}:{right?:boolean}) {
  return <svg aria-hidden="true" className={`pointer-events-none absolute top-1/2 hidden w-[23%] max-w-[365px] -translate-y-1/2 lg:block ${right?'right-0':'left-0'}`} viewBox="0 0 350 350" fill="none">
    <defs>
      <linearGradient id={right?'glass':'layer'} x1="0" y1="0" x2=".8" y2="1">
        <stop stopColor="#eae4ff"/><stop offset="1" stopColor="#b39aff"/>
      </linearGradient>
      <pattern id={right?'hatch':'dots'} width="5" height="5" patternUnits="userSpaceOnUse">
        <circle cx="1" cy="1" r=".85" fill="#392575"/>
      </pattern>
    </defs>
    <g stroke="#25194c" strokeLinejoin="round" strokeWidth="2.1" strokeLinecap="round">
      <path strokeWidth="1.65" strokeDasharray="5 7" d={right?'M25 263C82 314 160 285 117 237C86 203 58 256 181 257S325 188 374 183':'M-25 89C90 57 106 199 50 172C4 150 92 103 143 179S228 317 323 249'}/>
      {right ? <g transform="rotate(12 190 175)">
        <rect x="88" y="91" width="177" height="135" rx="15" fill="#392179"/>
        <rect x="88" y="91" width="177" height="135" rx="15" fill="url(#hatch)"/>
        <rect x="81" y="85" width="177" height="135" rx="14" fill="white"/>
        <path d="M81 115V99Q81 85 95 85H244Q258 85 258 99V115Z" fill="url(#glass)"/>
        {[96,108,120].map(x=><circle key={x} cx={x} cy="100" r="3" fill="#fff" strokeWidth="1.5"/>)}
        <rect x="98" y="133" width="52" height="65" rx="6" fill="#eae3ff"/>
        <path d="M124 144Q126 164 143 165Q125 168 124 186Q122 168 105 165Q122 163 124 144Z" fill="#8d65ff"/>
        <path d="M165 139H234M165 151H215" strokeWidth="4"/>
        <rect x="165" y="170" width="67" height="24" rx="7" fill="#aa91ff"/>
        <path d="M210 177L293 208L262 220L285 249L268 263L244 231L227 257Z" fill="#261653"/>
        <path d="M205 173L288 204L257 216L280 245L263 259L239 227L222 253Z" fill="#9070ff"/>
        <path d="M213 182L223 231" stroke="white" strokeWidth="3"/>
        <path d="M198 167l-8-6m19 1 1-10m-15 25-9 2"/>
      </g> : <g transform="translate(165 164) rotate(-10)">
        {[55,0,-55].map((y,i)=><g transform={`translate(0 ${y})`} key={y}>
          <path d="M-99 0L-98 13Q-98 20 -87 25L-9 64Q0 68 10 63L90 23Q100 18 100 11V0Z" fill={i===1?'#ab92ff':'#6342cb'}/>
          <path d="M0 52V66L91 23Q100 18 100 11V0Z" fill="url(#dots)"/>
          <path d="M-91 -9L-11 -49Q0 -54 11 -49L91 -9Q109 0 91 9L11 49Q0 54 -11 49L-91 9Q-109 0 -91 -9Z" fill={['#b8a3ff','#fff','url(#layer)'][i]}/>
        </g>)}
        <path d="M-43 -55L-5 -72Q0 -75 6 -72L42 -55L5 -37Q0 -35 -6 -38Z" fill="#7349ee"/>
        <path d="M-42 -44L0 -24L42 -44M-42 -33L0 -13L42 -33" strokeWidth="5"/>
      </g>}
      {(right?[[57,88,17],[289,75,10],[182,296,8]]:[[65,239,18],[271,80,14],[290,190,7]]).map(([x,y,r],i)=><path key={x} transform={`translate(${x} ${y}) scale(${r/20})`} d="M0 -21Q3 -3 19 0Q3 3 0 21Q-3 3 -19 0Q-3 -3 0 -21Z" fill={['#ffe977','#a389ff','#33205c'][i]} strokeWidth={40/r}/>)}
    </g>
  </svg>
}
