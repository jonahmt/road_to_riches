import { useId } from "react";
import { team } from "./Locator";
import "./ventureReveal.css";

// Each of the five cards puts its own sign in the same engraved sky.
function Sign({ id }: { id: number }) {
  if (id === 2 || id === 4) return <g transform="rotate(-14)">
    <path d="M-18-13 5-21 21-9 21 12-3 22-18 10Z" fill="#fff3bd"/>
    <path d="M-18-13-3-1V22L-18 10Z" fill="#b37744"/>
    <path d="M-3-1 21-9V12L-3 22Z" fill="#ffcf70"/>
    <path d="M-11-5v.2M-11 8v.2M3 3v.2M15 9v.2M3 14v.2M15-2v.2" strokeWidth="4.7" strokeLinecap="round"/>
    <ellipse cy="-11" rx="4.3" ry="2.7" fill="#b14436" stroke="none"/>
    {id === 4 && <path fill="#fffef1" strokeWidth="1" d="M18-26 20-18 27-16 20-14 18-6 16-14 9-16 16-18Z"/>}
  </g>;
  if (id === 3) return <g>
    <path fill="#fff1be" d="M-21 18H21L17 14V-2Q17-16 0-23-17-16-17-2V14Z"/>
    <path fill="#286376" d="M-10 17V-2Q-10-10 0-15 10-10 10-2V17Z"/>
    <path stroke="#ffedac" fill="#ffedac" d="M0-7 1 0 6 2 1 3 0 10-1 3-6 2-1 0Z"/>
  </g>;
  if (id === 5) return <path fill="#af3f38" d="M0 20Q-31-4-16-15-7-21 0-10 7-21 16-15 31-4 0 20Z"/>;
  return <g>
    <circle r="15" fill="none"/>
    <path fill="#fff9df" d="M0-25 6-6 24 0 6 6 0 25-6 6-24 0-6-6Z"/>
    <path fill="#13213c" stroke="none" d="M0 0V-25L6-6ZM0 0H24L6 6ZM0 0V25L-6 6ZM0 0H-24L-6-6Z"/>
  </g>;
}

function Citadel({ id }: { id: number }) {
  const uid = useId();
  const ref = (name: string) => `url(#${uid}-${name})`;
  const frame = "M7 267V62Q48 57 56 14L137 14Q159 13 180 4 200 13 224 14H304Q312 56 353 62V267Z";
  return <svg className="tv-engraving" viewBox="0 0 360 276" aria-hidden="true" focusable="false"
    stroke="#12223c" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round">
    <defs>
      <clipPath id={uid + "-window"}><path d={frame}/></clipPath>
      <linearGradient id={uid + "-sky"} x2="0" y2="1">
        <stop stopColor="#192d50"/><stop offset=".44" stopColor="#38758b"/>
        <stop offset=".77" stopColor="#e59a74"/><stop offset="1" stopColor="#ffd289"/>
      </linearGradient>
      <pattern id={uid + "-hatch"} width="5.6" height="6" patternUnits="userSpaceOnUse">
        <path stroke="#10243d" strokeWidth=".8" d="M0 6 5.6 0"/>
      </pattern>
      <g id={uid + "-spire"}>
        <path fill="#efd39a" d="M-13 80V6H13V80"/>
        <path fill="#947769" stroke="none" d="M1 8H13V80H-2Z"/>
        <path fill={ref("hatch")} stroke="none" d="M-3 8H12V80H-3Z"/>
        <path fill="#ffd689" d="M-17 1H17L14 10H-14Z"/>
        <path fill="#335978" d="M-19 2Q-6-16 0-53 6-16 19 2Z"/>
        <path fill="#142845" stroke="none" d="M0-45 4-17 16 1H-1Z"/>
        <path fill="none" stroke="#8bbbc4" strokeWidth="1.3" d="M-10-7-4-21M-6-6-3-14"/>
        <path d="M0-49V-66"/>
        <path fill="#bf453f" strokeWidth="1.3" d="M0-64Q9-69 22-62L13-61 17-56Q5-59 0-55Z"/>
        <path strokeWidth="1.5" fill="#18273d" d="M-9 32V19Q-7 12-5 19V32ZM3 33V19Q5 12 7 19V33Z"/>
        <path d="M-14 42H14M-14 45H14M-9 56V63M-5 56V63"/>
      </g>
      <path id={uid + "-cypress"} d="M-6 0-13-13-9-12-15-27-10-24-11-42-7-37Q-9-53 0-78L7-48 9-51 8-31 13-35 10-20 15-23 12-6 6 0Z"/>
    </defs>

    <g clipPath={ref("window")}>
      <path d="M0 0H360V218H0Z" fill={ref("sky")}/>
      <g stroke="none" fill="#fbdb97">
        {Array.from({ length: 28 }, (_, n) =>
          <path key={n} opacity={n % 2 ? ".17" : ".08"} transform={`rotate(${n*360/28} 111 108)`}
            d="M108 65 102-60 117-60 114 65Z"/>)}
        <path d="M5 92H71Q61 83 49 85 39 63 20 78L0 79ZM140 131H259L232 126Q221 115 210 121 187 94 169 125Z" opacity=".65"/>
        <path d="M248 93 294 88Q307 63 325 80L362 77V93ZM4 143 42 140 57 134 98 143Z" opacity=".48"/>
        <path d="M54 100H20M154 136H131M322 99H348M198 100H173" stroke="#ffe8b5" strokeWidth="1.2"/>
      </g>
      <g transform="translate(111 108)">
        <circle r="50" fill="none" stroke="#e8bf78" strokeWidth="1.3"/>
        <circle r="43" fill="#f3ae50"/>
        <circle r="39" fill="#ffde83" stroke="#fff1be"/>
        <circle r="33" fill="none" stroke="#aa623c" strokeWidth="1" strokeDasharray="1 4"/>
        <Sign id={id}/>
      </g>
      <path d="M0 170 33 149 50 159 68 151 130 180 178 138 211 165 281 126 291 135 339 102 372 129V228H0Z" stroke="none" fill="#52647a"/>
      <path d="M0 196 34 178 49 186 73 172 146 194 268 172 324 149 336 154 365 130V228H0Z" stroke="none" fill="#263954"/>
      <path d="M0 209H360V276H0Z" fill="#497c87"/>
      <path d="M62 220H143M130 227H177M85 234H136M182 236H272M106 248H146M155 241H165M190 256H242" stroke="#ffc984" strokeWidth="2.7"/>

      <use href={"#" + uid + "-spire"} transform="translate(281 111) scale(.71)"/>
      <use href={"#" + uid + "-spire"} transform="translate(218 84) scale(.91)"/>
      <use href={"#" + uid + "-spire"} transform="translate(188 123) scale(.71)"/>
      <path fill="#eec98a" d="M179 135 247 98 281 135V185H179Z"/>
      <path fill="#2c516e" d="M169 138 202 103 252 101 288 138H257L237 119 218 138Z"/>
      <path fill="#213653" d="M214 143 237 112 262 143H255V185H218V143Z"/>
      <path d="M224 185V145L237 124 249 145V185Z" fill="#ffe0a1"/>
      <path d="M231 181V161Q237 148 243 161V181ZM236 139V147M191 148V158M201 148V158M210 148V158" fill="#132440" strokeWidth="3"/>
      <use href={"#" + uid + "-spire"} transform="translate(264 129) scale(.89)"/>
      <use href={"#" + uid + "-spire"} transform="translate(175 155) scale(.52)"/>
      <path fill="#b98c63" d="M163 174H288L283 192 235 203 168 191Z"/>
      <path d="M167 182H285" stroke="#f8d999" strokeWidth="3"/>

      <path fill="#e3be81" d="M17 177H226V222L210 224Q209 195 187 194 164 195 164 225H148Q148 192 124 192 101 193 99 225H84Q80 195 61 195 41 195 39 225H17Z"/>
      <path fill="#705869" d="M97 225Q101 190 124 192 109 197 110 225ZM162 225Q164 192 187 194 174 199 173 225Z"/>
      <path fill={ref("hatch")} stroke="none" d="M20 187H210L208 197 171 190 157 224 149 225 137 194 111 191 99 215 75 197 20 208Z"/>
      <path d="M24 176H225M24 182H206M92 191V199M156 191V199" strokeWidth="2.6"/>
      <path fill="#192c44" d="M0 198 65 191 71 209 62 218 80 226 93 262 140 269 268 270 224 251 194 223 211 215 198 201 236 195 288 164 332 171 360 151V276H0Z"/>
      <g fill="#152a3e">
        {[[15,206,1.7],[45,204,1],[70,246,.66],[268,209,.57],[300,195,1.2],[329,202,1.06],[351,186,1.8]].map(([x,y,s]) =>
          <use key={x} href={"#" + uid + "-cypress"} transform={`translate(${x} ${y}) scale(${s})`}/>)}
      </g>
      <path d="M36 187 45 153 43 173M264 198 287 182 279 195 300 180M240 217 252 209M62 237 44 221 60 227M312 164 326 149 319 165" stroke="#64828b" fill="none"/>
      <path d="M9 255Q69 243 103 259L141 265H219L249 251 289 241 317 222 357 217V275H7Z" fill="#0e1a32"/>
    </g>
    <path d={frame} fill="none" strokeWidth="6"/>
    <path d={frame} fill="none" stroke="#ebbc68" strokeWidth="2"/>
    {[false,true].map(mirror => <g key={Number(mirror)} transform={mirror ? "translate(360) scale(-1 1)" : undefined}>
      <path fill="#16334a" d="M8 11 30 16 11 21 16 43 5 26ZM21 38Q41 12 48 14 49 25 21 38Z"/>
      <path fill="#d6913c" d="M18 48 24 53 30 48 24 43ZM17 254 22 234 27 254 53 258 26 262 22 266Z"/>
    </g>)}
    <path className="tv-star" fill="#fff5c0" d="M180 241 184 255 201 258 184 261 180 274 176 261 159 258 176 255Z"/>
  </svg>;
}

function VentureBackdrop({ grid }: { grid: unknown }) {
  // The claim is already in the authoritative snapshot. It has owners, not a
  // history of the card drawn at each position, so keep those two facts apart.
  const cells = grid && typeof grid === "object" && "cells" in grid && Array.isArray(grid.cells)
    ? grid.cells : [];
  return <span className="tv-replay" aria-hidden="true">
    {Array.from({ length: 64 }, (_, index) => {
      const row = cells[Math.floor(index / 8)];
      const id = Array.isArray(row) ? row[index % 8] : null;
      return typeof id === "number" && team[id]
        ? <span key={index} data-owner={id} style={{ backgroundColor: team[id] }}/>
        : <span key={index}/>;
    })}
  </span>;
}

export function VentureReveal({ data, grid }: { data: Record<string, unknown>; grid?: unknown }) {
  const name = String(data.name ?? "Venture Card");
  const description = String(data.description ?? "");
  const id = Number(data.card_id);
  return <>
    <VentureBackdrop grid={grid}/>
    <span className="tv-card">
      <span className="tv-heading">
        Venture Card
        {data.card_id != null && Number.isInteger(id) && <span>№ {String(id).padStart(3, "0")}</span>}
      </span>
      <Citadel id={id}/>
      <strong id="venture-card-title">{name}</strong>
    </span>
    {description && <span className="tv-description">{description}</span>}
  </>;
}
