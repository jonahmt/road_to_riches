import { useId, type ReactNode } from "react";
import { formatGold } from "./format";
import { NativeBitmapText } from "./NativeBitmapText";
import { statusTexture, suitIcon } from "./assets/gameAssetPack";

/** ui_game_003 renders balances as cells of a vertical IA8 texture, with
 * different pane scales and a fixed right edge for each balance. */
function Balance({ value, cash }: { value: number; cash: boolean }) {
  const atlas = statusTexture("numberAtlas");
  const text = String(value);
  const right = cash ? 122.5 : 226;
  const width = cash ? 14 : 16.5;
  const height = cash ? 13.7 : 16;
  const advance = Math.min(cash ? 10.7 : 12.9, (cash ? 68 : 85) / text.length);
  return <g role="img" aria-label={`${cash ? "Ready cash" : "Net worth"} ${formatGold(value)}`}>
    {atlas ? [...text].map((digit, index) => {
      const x = right - width - advance * (text.length - index - 1);
      if (digit === "-") return <rect key={index} x={x + 3} y={26} width={6} height={1.5} fill="white" />;
      const cell = 1 + Number(digit);
      return <svg key={index} x={x} y={cash ? 20.1 : 19.2} width={width} height={height}
        viewBox={`0 ${cell * 20} 20 20`} preserveAspectRatio="none" overflow="hidden">
        <image href={atlas} width={20} height={400} />
      </svg>;
    }) : <text x={right} y={32} fill="var(--game-ui-ink, white)" textAnchor="end" fontSize={cash ? 14 : 16}>{text}</text>}
  </g>;
}

const suitGlyphs: Record<string, string> = { SPADE: "♠", HEART: "♥", DIAMOND: "♦", CLUB: "♣" };
const seatColors = ["#0064ff", "#e60011", "#f19ec2", "#ffe900"];
const portraitFrames = [
  [-6.6, -4.2, 60, 43.1], [3, 1.4, 32, 32.6], [2.4, 1, 33.6, 34], [1.9, 2, 34.1, 33],
];

export function FortuneStreetStatusArt({ seat, name, portrait, portraitFallback, suits, cash, worth, current, indicators, projectColor }: {
  seat: number; name: string; portrait?: string; portraitFallback: ReactNode; suits: { suit: string; owned: boolean }[];
  cash: number; worth: number; current: boolean; indicators: ReactNode; projectColor?: string;
}) {
  const id = useId().replace(/:/g, "");
  const color = projectColor ?? seatColors[seat % seatColors.length];
  const [px, py, pw, ph] = portraitFrames[seat % portraitFrames.length];
  const art = (key: "strip.left"|"strip.right"|"cursor"|"coin"|"suitBack", x: number, y: number, width: number, height: number) => {
    const url = statusTexture(key);
    return url && <image href={url} x={x} y={y} width={width} height={height} preserveAspectRatio="none" />;
  };
  const hasStrip = Boolean(statusTexture("strip.right"));
  return <svg className="trodain-status-art" viewBox="0 0 230 37" preserveAspectRatio="none">
    <defs>
      <clipPath id={id + "-portrait"}><rect x={1} y={0.5} width={36} height={35} rx={3} /></clipPath>
      <filter id={id + "-stroke"} x="-5%" y="-30%" width="112%" height="160%">
        <feMorphology in="SourceAlpha" operator="dilate" radius="1.05" />
        <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0"/>
        <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <mask id={id + "-cursor"} maskUnits="userSpaceOnUse" x="-22" y="0" width="23" height="36">
        {art("cursor", -24, 2.2, 24, 30)}
      </mask>
    </defs>
    {current && <g aria-hidden="true">
      <path d="M-19 3L0 17.5 -19 32Z" stroke="#152b60" strokeWidth={1.35} fill={color}/>
      <rect x={-23} y={2.2} width={24} height={30} fill={color} mask={`url(#${id}-cursor)`}/>
    </g>}
    <rect x={0} y={0.3} width={230} height={35.8} rx={4.3} fill={color} />
    <rect x={0.7} y={0.65} width={228.6} height={35} rx={4} fill="none" stroke="white" strokeOpacity=".24" strokeWidth={1} />
    {hasStrip ? <>
      {art("strip.left", 34.2, -0.2, 94, 37)}
      {art("strip.right", 125.8, -0.2, 106, 37)}
    </> : <path d="M38 19H126L140 3H227V34H38Z" fill="var(--game-ui-panel, #080829)" />}
    {portrait
      ? <image href={portrait} x={px} y={py} width={pw} height={ph} preserveAspectRatio="none" clipPath={`url(#${id}-portrait)`}/>
      : <foreignObject x={2} y={1} width={34} height={34}>{portraitFallback}</foreignObject>}
    {art("coin", 40.2, 20.3, 12, 12.9) || <g aria-hidden="true">
      <circle cx={46.2} cy={26.75} r={5.7} fill="#e9b65d" stroke="#ffe0a3" strokeWidth={0.75} />
      <text x={46.2} y={29.1} textAnchor="middle" fill="#503016" fontWeight={800} fontSize={7}>G</text>
    </g>}
    <g aria-label={suits.map(s => s.suit.toLowerCase() + (s.owned ? " owned" : " missing")).join(", ")} role="img">
      {art("suitBack", 159.1, 2.3, 68, 15.2)}
      {suits.map(({ suit, owned }, i) => {
        const x = 159.4 + i * 16.9;
        const icon = suitIcon(suit);
        if (icon) return owned && <image key={suit} href={icon} x={x} y={2.6} width={16.6} height={14.5} />;
        return <g key={suit}>
          <rect x={x} y={3} width={15.5} height={13.3} rx={1.4} fill="#183b52" stroke="#8fb9bc" strokeWidth={0.5} />
          <text x={x + 7.75} y={13.3} textAnchor="middle" fontSize={9}
            fill={owned ? "#ffe6a5" : "#83a4ac"} opacity={owned ? 1 : 0.6}>{suitGlyphs[suit]}</text>
        </g>;
      })}
    </g>
    <foreignObject x={37.1} y={1.9} width={121} height={19.6} filter={`url(#${id}-stroke)`}>
      <div className="trodain-status-name"><NativeBitmapText text={name} size={11.2} />{indicators}</div>
    </foreignObject>
    <Balance value={cash} cash /><Balance value={worth} cash={false} />
  </svg>;
}
