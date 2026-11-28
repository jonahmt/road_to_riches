import { Canvas } from "@react-three/fiber";
import { Suspense, useMemo, type CSSProperties } from "react";
import {
  FortuneStreetCharacter,
  fortuneStreetCharacterAssetsAvailable,
} from "./board3d/FortuneStreetCharacter";
import { DEFAULT_CHARACTER_ROSTER } from "./board3d/fortuneStreetCharacterRoster";

export type AuctionBidderFigure = {
  playerId: number;
  active?: boolean;
  passed?: boolean;
};

export function auctionBidderFiguresAvailable(): boolean {
  return fortuneStreetCharacterAssetsAvailable(DEFAULT_CHARACTER_ROSTER);
}

/** One pointer-transparent canvas spanning the four 79px source bidder slots. */
export function AuctionBidderFigures({ bidders, className = "" }: {
  bidders: readonly AuctionBidderFigure[];
  className?: string;
}) {
  const visible = bidders.filter((bidder) => !bidder.passed);
  const available = useMemo(auctionBidderFiguresAvailable, []);
  if (!available || visible.length === 0) return null;

  const center = (bidders.length - 1) / 2;
  const style = {
    position: "absolute", left: 0, bottom: 52, width: bidders.length * 79, height: 105,
    pointerEvents: "none", zIndex: 1,
  } satisfies CSSProperties;
  return <div className={`auction-bidder-figures ${className}`} style={style}
    aria-hidden="true" data-actor-count={visible.length}>
    <Canvas orthographic camera={{ position: [0, 4.4, 10], zoom: 25 }}
      gl={{ alpha: true, antialias: true }} dpr={[1, 1.5]} style={{ pointerEvents: "none" }}>
      <ambientLight intensity={1.55} />
      <directionalLight position={[-3, 6, 8]} intensity={2.1} />
      <Suspense fallback={null}>
        {visible.map((bidder) => {
          const slot = bidders.indexOf(bidder);
          return <group key={bidder.playerId}
            position={[(slot - center) * (79 / 25), -1.35, bidder.active ? .35 : 0]}
            scale={bidder.active ? 1.08 : 1}>
            <FortuneStreetCharacter playerId={bidder.playerId} reduced={false} action="waiting" />
          </group>;
        })}
      </Suspense>
    </Canvas>
  </div>;
}
