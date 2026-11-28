import { useEffect, useState, type CSSProperties } from "react";
import { characterForPlayer } from "./board3d/fortuneStreetCharacterRoster";
import { PlayerPortrait } from "./board3d/PlayerPortrait";
import { formatGold } from "./format";
import { TRODAIN_PLAYER_COLORS } from "./fortuneStreetBoard";
import { PLAYER_COLORS } from "./boardColors";
import { usesLocalTrodainBackdrop } from "./assets/board3dAssetPack";
import { nativePlayerPortrait } from "./nativeGameUiAssets";
import { stockPrice, type GameState, type SquareInfo } from "./protocol";
import { districtLabel } from "./stockOverlay";
import type { ShopUiVariant } from "./shopDesignSelection";
import "./fortuneStreetPurchaseAssets.css";
import { uiAsset } from "./assets/gameAssetPack";

const certificate = uiAsset("stock.certificate");

function seatIdentity(playerId: number, project: boolean) {
  const palette = project && !usesLocalTrodainBackdrop ? PLAYER_COLORS : TRODAIN_PLAYER_COLORS;
  const character = characterForPlayer(playerId);
  return {
    name: character?.displayName ?? `Player ${playerId + 1}`,
    portrait: nativePlayerPortrait(character?.portraitKey),
    color: palette[playerId % palette.length] ?? "#a7b7cb",
  };
}

function PurchasePortrait({ seat, playerId }: { seat: ReturnType<typeof seatIdentity>; playerId: number }) {
  return <span className="purchase-seat-portrait">
    {seat.portrait ? <img src={seat.portrait} alt="" />
      : <PlayerPortrait color={seat.color} playerId={playerId} />}
  </span>;
}

export function FortuneStreetPurchaseAssets({ state, square, playerId, showToggle = true, projectVariant, summary }: {
  state: GameState;
  square?: SquareInfo;
  playerId: number | null;
  showToggle?: boolean;
  projectVariant?: ShopUiVariant;
  summary?: "investment";
}) {
  const [assetsVisible, setAssetsVisible] = useState(true);
  useEffect(() => {
    function toggleAssets(event: KeyboardEvent) {
      if (!square || event.key.toLowerCase() !== "b" || event.repeat) return;
      const target = event.target;
      if (target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement || target instanceof HTMLSelectElement) return;
      event.preventDefault();
      setAssetsVisible((visible) => !visible);
    }
    window.addEventListener("keydown", toggleAssets, true);
    return () => window.removeEventListener("keydown", toggleAssets, true);
  }, [square?.id]);
  const district = square?.property_district ?? -1;
  const hasDistrict = typeof district === "number" && Number.isInteger(district) && district >= 0;
  const prices = new Map(state.stock.stocks.map((stock) => [stock.district_id, stockPrice(stock)]));
  const price = hasDistrict ? prices.get(district) : undefined;
  const buyer = state.players.find((player) => player.player_id === playerId);
  const identity = buyer ? seatIdentity(buyer.player_id, Boolean(projectVariant)) : null;
  const ownedStock = Object.entries(buyer?.owned_stock ?? {});
  const holdings = ownedStock.every(([id, quantity]) => quantity === 0 || prices.has(Number(id)))
    ? ownedStock.reduce((sum, [id, quantity]) => sum + (prices.get(Number(id)) ?? 0) * quantity, 0)
    : null;
  const property = (buyer?.owned_properties ?? []).reduce(
    (sum, id) => sum + (state.board.squares.find((shop) => shop.id === id)?.shop_current_value ?? 0), 0,
  );

  return <div className={`purchase-assets ${assetsVisible ? "is-visible" : "is-hidden"}${projectVariant ? " original-game-ui" : ""}`} data-variant={projectVariant} data-summary={summary}>
    {square && showToggle && <button className="purchase-assets-toggle" type="button" aria-pressed={assetsVisible}
      onClick={() => setAssetsVisible((visible) => !visible)}>
      <kbd>B</kbd> Toggle asset display
    </button>}
    <div className="purchase-assets-panels" aria-hidden={!assetsVisible}>
    {hasDistrict && <section className="purchase-market" aria-label={`${districtLabel(district)} stocks`}>
      <div className="purchase-share-price">
        <span title={districtLabel(district)}>{certificate ? <img src={certificate} alt={districtLabel(district)} />
          : projectVariant ? <span className="purchase-share-certificate" aria-label={districtLabel(district)} />
          : districtLabel(district)}</span>
        <strong aria-label={price !== undefined ? `Share price ${formatGold(price)} gold` : "Share price unavailable"}>
          {price !== undefined ? formatGold(price) : "–"} {price !== undefined && <small>G</small>}
        </strong>
      </div>
      <ul aria-label="District shares held">
        {state.players.map((player) => {
          const seat = seatIdentity(player.player_id, Boolean(projectVariant));
          const quantity = player.owned_stock?.[district] ?? 0;
          return <li key={player.player_id} style={{ "--purchase-seat": seat.color } as CSSProperties}
            title={`${seat.name}: ${formatGold(quantity)} shares`}>
            <PurchasePortrait seat={seat} playerId={player.player_id} />
            <strong aria-label={`${seat.name}: ${formatGold(quantity)} shares`}>{quantity ? formatGold(quantity) : "–"}</strong>
          </li>;
        })}
      </ul>
    </section>}
    {buyer && identity && <section className="purchase-buyer" aria-label={`${identity.name} assets`}
      style={{ "--purchase-seat": identity.color } as CSSProperties}>
      <div className="purchase-buyer-name">
        <PurchasePortrait seat={identity} playerId={buyer.player_id} />
        <strong>{identity.name}</strong>
      </div>
      <dl>
        {summary !== "investment" && <div><dt>Stocks</dt><dd>{holdings ?? "–"}</dd></div>}
        <div><dt>Ready cash</dt><dd>{buyer.ready_cash}</dd></div>
        <div><dt>Net worth</dt><dd>{holdings === null ? "–" : buyer.ready_cash + property + holdings}</dd></div>
      </dl>
    </section>}
    </div>
  </div>;
}
