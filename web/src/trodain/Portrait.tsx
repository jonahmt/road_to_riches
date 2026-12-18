// Crest silhouettes and face colors match the court miniatures in seat order.
function Eyes({x=0,y=0,light=false}:{x?:number;y?:number;light?:boolean}) {
  return <g transform={`translate(${x} ${y})`}>
    <g className="th-eyes" fill={light?"#fff4bf":"#1b1727"} stroke="none">
      {[24,42].map(cx=><g key={cx}>
        <ellipse cx={cx} cy="39" rx="2.7" ry="4.5"/>
        <circle cx={cx-.6} cy="37.6" r="1" fill="white"/>
      </g>)}
    </g>
  </g>;
}

function Dragon() {
  return <>
    <path d="M18 30Q5 22 9 6L25 22 33 7 42 22Q53 18 57 5 61 22 48 31" fill="#ffcd65"/>
    <path d="M16 29 2 24 9 42 20 43M51 31 64 23 59 39 47 46" fill="#58cad4"/>
    <path d="M12 41Q9 21 31 19 53 16 55 38L53 49Q46 64 32 62 19 60 12 41Z"/>
    <path d="M15 34Q30 26 36 39L45 29 54 32Q46 16 26 22L21 24Z" fill="#9de5df" opacity=".5" stroke="none"/>
    <path d="M20 31 28 34M46 31 38 34" fill="none"/>
    <Eyes y={-1}/>
    <path d="M19 49Q21 66 37 62 50 60 49 47Z" fill="#ffda86"/>
    <path d="M16 49Q17 42 32 43 49 40 51 48 51 55 43 55L24 56Q16 56 16 49Z" fill="#79d9d0"/>
    <path d="M22 48l3 2m18-3-3 3" fill="none"/>
    <path d="M33 18 29 23 33 29 37 23Z" fill="#fff1aa" strokeWidth="1.3"/>
  </>;
}

function King() {
  return <>
    <path d="M14 36Q9 18 35 18 56 16 53 38L57 50 49 49 49 57 34 68 15 57 16 52 9 52Z" fill="#75392f"/>
    <path d="M15 30Q13 44 20 48L34 54 49 45 51 28Z" fill="#efad74"/>
    <Eyes/>
    <path d="M20 34l7-1m12 0 7 1" fill="none"/>
    <path d="M32 46Q25 40 16 49L12 47Q15 59 33 52 54 58 54 46L50 49Q42 42 32 46Z" fill="#a54d31"/>
    <path d="M21 51Q25 47 29 48M40 48l5 3M28 57l5 4 1-4" fill="none" stroke="#ed985d" strokeWidth="1.5"/>
    <path d="M14 31 9 9 23 18 33 3 44 18 58 8 51 31Q33 26 14 31Z" fill="#ffc645"/>
    <path d="M14 26Q31 19 52 26M15 15l2 6M33 10l-4 7" stroke="#fff3ac" strokeWidth="2" fill="none"/>
    <path d="M33 14 28 22 33 28 39 21Z" fill="var(--banner)" strokeWidth="1.3"/>
  </>;
}

function Princess() {
  return <>
    <path d="M11 33Q8 13 32 15 55 12 54 33 50 44 61 53L49 59 42 55 37 61 23 56 13 61 5 55Q15 45 11 33Z" fill="#642c46"/>
    <path d="M13 31Q14 55 33 56 52 54 52 32L42 22Z" fill="#ffc799"/>
    <path d="M10 33Q15 14 29 17 48 12 55 34 43 31 37 25 30 35 10 35Z" fill="#9f4754"/>
    <path d="M11 28Q21 18 29 21M44 22l5 5M11 53l4-6M51 43l5 10" stroke="#ed947b" strokeWidth="1.5" fill="none"/>
    <Eyes y={1}/>
    <path d="M18 37l4 2m26-2-4 2M30 48q3 3 6 0" strokeWidth="1.6" fill="none"/>
    <path d="M19 45h4m20 0h4" stroke="#e67a6c" strokeWidth="3"/>
    <path d="M21 20 18 9 27 13 33 3 40 13 49 9 45 20Q33 15 21 20Z" fill="var(--banner)"/>
    <path d="M33 10 29 15 33 20 37 15Z" fill="#46e0e3" strokeWidth="1.2"/>
    <path d="M14 42l4 6-4 4-4-4Zm38 0 4 6-4 4-4-4ZM33 55l5 6-5 6-5-6Z" fill="#52c9ca" strokeWidth="1.6"/>
  </>;
}

function Knight() {
  return <>
    <path d="M27 26Q14 0 51 4L62 12 50 11 57 20 44 17Q32 14 36 27Z"/>
    <path d="M30 18Q31 8 47 8" fill="none" stroke="#b1dbc4" strokeWidth="1.7"/>
    <path d="M10 42Q9 21 32 19 57 20 56 44L53 54 33 63 13 54Z" fill="#90a4bc"/>
    <path d="M12 35Q31 29 50 32L39 23 26 22 18 26Z" fill="#eaf3ed" stroke="none"/>
    <path d="M13 33 33 35 54 33 51 47 33 54 15 47Z" fill="#11192c"/>
    <path d="M30 21v11m4-11v11m-17 17 16 8 17-8" fill="none" strokeWidth="1.3"/>
    <Eyes y={3} light/>
    <path d="M29 33h8l-4 6Z" fill="#ffd975" strokeWidth="1.2"/>
    <circle cx="12" cy="40" r="4.3" fill="#ffc95b"/>
    <circle cx="54" cy="40" r="4.3" fill="#ffc95b"/>
  </>;
}

export function Portrait({index}:{index:number}) {
  const Face=[Dragon,King,Princess,Knight][index%4];
  return <svg className="th-knight" aria-hidden="true" viewBox="0 0 66 78" stroke="#111d30" fill="var(--banner)" strokeWidth="2.1" strokeLinejoin="round" strokeLinecap="round">
    <path d="M2 25L32 15 64 25 59 56Q51 69 33 76 12 67 7 56Z" fill="#f6cd7e"/>
    <path d="M6 28L33 19 60 28 55 55Q49 65 33 72 17 64 11 55Z"/>
    <path d="M33 19v53Q49 65 55 55L59 29Z" fill="#0d213b" opacity=".3" stroke="none"/>
    <Face/>
  </svg>;
}
