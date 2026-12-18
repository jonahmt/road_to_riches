import { courtName } from "../atlas/catalog.ts";
import { gameClock } from "./gameClock";
import { useEffect, useRef, useState } from "react";
import { CourtNotice } from "./CourtNotice";
import { Growth, purchaseTour } from "./Growth";
import { adjustedRent } from "./models";
import { isExchangeRequest, TrodainHud, useStockOffer } from "./TrodainHud";
import { TrodainDie } from "./TrodainDie";
import { ROUTE_MS, STEP_MS } from "./camera";
import { CourtSound } from "./sound";
import { createCourt, type Frame } from "./scene";
import { useInvestment } from "./Investment";
import { ShopInfo } from "./ShopInfo";
import { getPathKeyActions } from "../controls";
import { readableType } from "../format";
import type { GameState, SquareInfo } from "../protocol";
import type { GameClientState, DiceState } from "../useGameClient";
import "./court.css";
import "./events.css";

export interface CourtSession {
  client:GameClientState;
  demo:boolean;
  requestVisible:boolean;
  onSubmit:(v:unknown)=>void;
  onStart:()=>void;
  rent:Frame["rent"];
  capital:Frame["rent"];
  onPurchaseComplete:()=>void;
  liquidationStock:GameClientState["pendingRequest"];
  backFromSale:()=>void;
}
interface Props {
  session:CourtSession;
  state:GameState|null;
  dice:DiceState|null;
  showDice:boolean;
  selectedSquare:SquareInfo|null;
  onSelectSquare:(id:number)=>void;
  squareSelection:{eligibleSquareIds:ReadonlySet<number>;chosenSquareIds?:ReadonlySet<number>;onConfirmSquare:(id:number)=>void}|null;
  focusDistrictId:number|null;
}
const sounds={promotion_completed:"promotion",shop_purchase:"buy",stock_price_changed:"stock",rent_payment:"pay",venture_card_revealed:"card"} as const;

export default function Court({session,state,dice,showDice,onSelectSquare,squareSelection,focusDistrictId,selectedSquare}:Props){
  const {client,demo,requestVisible,onSubmit,onStart,rent}=session;
  const host=useRef<HTMLDivElement>(null);
  const scene=useRef<ReturnType<typeof createCourt>|null>(null);
  const audio=useRef(new CourtSound());
  const [ready,setReady]=useState(false);
  const [fail,setFail]=useState("");
  const [sound,setSound]=useState(true);
  const [overview,setOverview]=useState(false);
  const [inspect,setInspect]=useState<number|null>(null);
  const [turn,setTurn]=useState(1);
  const [rolling,setRolling]=useState(false);
  const [armed,setArmed]=useState<GameClientState["pendingRequest"]>(null);
  const released=useRef(false);
  const [landing,setLanding]=useState(false);
  const [aiCast,setAiCast]=useState(false);
  const [handoff,setHandoff]=useState(false);
  const actor=state?.players[state.current_player_index];
  const cpu=actor?.player_id!==client.playerId;
  const active=client.presentations[0];
  const [visit,setVisit]=useState({id:"",index:0});
  const index=visit.id===active?.requestId?visit.index:0;
  const tour=purchaseTour(active,index);
  const investmentResult=active?.type==="shop_investment"?{
    id:active.requestId,squareId:Number(active.data.square_id),oldPrice:Number(active.data.old_price),
    newPrice:Number(active.data.new_price),oldValue:active.data.old_value==null?undefined:Number(active.data.old_value),
  }:undefined;
  const target=active&&tour.active ? tour.stop?.square_id??Number(active.data.square_id) : investmentResult?.squareId;
  const pending=client.pendingRequest;
  // A bank visit interrupts walking without consuming the remaining steps.
  // Keep the die mounted so it can return without replaying the throw.
  const showCounter=showDice&&pending?.type!=="BUY_STOCK"&&(!active||active.type==="suit_collected");
  const purchased=client.responsePending&&(pending?.type==="BUY_SHOP"||pending?.type==="FORCED_BUYOUT");
  const request=session.liquidationStock ?? (requestVisible&&!purchased?pending:null);
  const winding=!!armed&&request===armed&&!demo&&!cpu&&!active&&client.status==="connected"&&
    client.gameOverWinner===undefined&&ready;
  const casting=!active&&(winding||aiCast||rolling);
  const stockOffer=useStockOffer(request);
  const trading=isExchangeRequest(request)&&!stockOffer.asking;
  const hudRequest=casting||landing||handoff?null:request;
  const cpuWindup=useRef(0);
  const busy=client.responsePending||!!active||client.status==="connecting"||casting||landing||handoff||!ready;
  const choices=request&&!casting&&!landing&&!client.responsePending?getPathKeyActions(request):[];
  function submit(v:unknown){
    if(busy)return;
    if(overview){scene.current?.map(false);setOverview(false)}
    audio.current.play("click");
    setInspect(null);
    if(v==="roll"&&request?.type==="PRE_ROLL"){
      released.current=false;
      setArmed(request);
      return;
    }
    onSubmit(v);
  }
  function release(){
    if(!winding||released.current||client.responsePending||handoff||rolling||landing)return;
    released.current=true;
    onSubmit("roll");
  }
  const investment=useInvestment(state,hudRequest);
  const investing=investment&&investment.phase!=="ask"?investment:undefined;
  const selection=active||trading||stockOffer.asking||pending?.type==="INVEST"?null:squareSelection;
  const winner=client.gameOverWinner;
  const shot=winner!=null?"victory":(tour.active||investmentResult)?"growth":focusDistrictId!==null?"market":
    trading?"exchange":(winding||aiCast)?"dice":
    investing?"cursor":selection?(selectedSquare&&selection.eligibleSquareIds.has(selectedSquare.id)?"cursor":"survey"):
    request?.type==="FORCED_BUYOUT"?"purchase":"follow";
  const paths=new Map<number,string>();
  for(const choice of choices) {
    const back=request?.data.undo_position;
    const id=choice.squareId??(Array.isArray(back)?state?.board.squares.find(
      sq=>sq.position[0]===back[0]&&sq.position[1]===back[1]
    )?.id:undefined);
    if(id!==undefined)paths.set(id,choice.key.toUpperCase());
  }
  const frame:Frame={
    shot,winner,investmentResult,
    investment:investment?.phase==="ask"?undefined:investment?.phase,
    growth:active&&tour.active?{
      id:active.requestId, purchased:Number(active.data.square_id), stops:tour.stops,
      step:tour.step, revealMs:tour.revealMs, pulseMs:tour.pulseMs,
    }:undefined,
    state:state!,rent,demo,focusDistrict:focusDistrictId,
    selecting:!!selection||!!investing, chosen:selection?.chosenSquareIds,
    paths,
    eligible:investing?.eligible??selection?.eligibleSquareIds??new Set(choices.flatMap(c=>c.squareId===undefined?[]:[c.squareId])),
    selected:target ?? investing?.square?.id ?? (selection?selectedSquare?.id??null:inspect),
    step:()=>audio.current.play("step"),
    pick(id,confirm){
      if(busy||stockOffer.asking)return;
      if(investment) {
        if(investment.phase==="select"&&investment.eligible.has(id)){
          audio.current.play("click");
          investment.change(confirm?"amount":"select",id);
        }
        return;
      }
      // Pointer interaction during travel inspects the tile only.
      if(selection) {
        if(!selection.eligibleSquareIds.has(id))return;
        setInspect(null);
        audio.current.play("click");
        if(confirm)selection.onConfirmSquare(id);
        else onSelectSquare(id);
        return;
      }
      setInspect(n=>n===id?null:id);
      audio.current.play("click");
    },
  };
  const latest=useRef(frame);
  latest.current=frame;
  useEffect(()=>{
    let live=true;
    // Avoid creating a throwaway WebGL context on React's development remount.
    const start=requestAnimationFrame(()=>{
      try{
        scene.current=createCourt(host.current!,latest.current,()=>{if(live)setReady(true)},setFail);
      }catch(e){setFail(String(e))}
    });
    return ()=>{live=false;cancelAnimationFrame(start);scene.current?.dispose();audio.current.dispose()};
  },[]);
  useEffect(()=>{scene.current?.update(frame)});
  // A gallery example can be revisited with the same request ID.
  useEffect(()=>{
    if(visit.id && visit.id!==active?.requestId)setVisit({id:"",index:0});
  },[active?.requestId,visit.id]);
  useEffect(()=>{
    scene.current?.reset();
    setOverview(false);
    setInspect(null);
  },[demo,client.pendingRequest?.type,winner,active?.requestId,session.liquidationStock,
    investment?.phase,investing?.square?.id,stockOffer.asking]);
  // A charge belongs to this exact prompt. A resync or change of turn
  // must not allow the next Space press to answer a different question.
  useEffect(()=>{
    if(armed&&!winding)setArmed(null);
  },[armed,winding]);
  useEffect(()=>{
    if(request?.type!=="CONFIRM_STOP"&&request?.type!=="CHOOSE_PATH"){
      setLanding(false);return;
    }
    setLanding(true);
    const id=gameClock.setTimeout(()=>setLanding(false),request.type==="CONFIRM_STOP"?360:STEP_MS);
    return ()=>gameClock.clearTimeout(id);
  },[request]);
  useEffect(()=>{
    if(!dice?.animationId){setRolling(false);return}
    gameClock.clearTimeout(cpuWindup.current);setHandoff(false);setAiCast(false);
    setArmed(null);setRolling(true);audio.current.play("dice");
    const id=gameClock.setTimeout(()=>setRolling(false),cpu?STEP_MS*4.25:ROUTE_MS);
    return ()=>gameClock.clearTimeout(id);
  },[dice?.animationId]);
  useEffect(()=>{
    if(active&&active.type!=="suit_collected")audio.current.play(sounds[active.type as keyof typeof sounds]??"click");
  },[active?.requestId]);
  useEffect(()=>{
    if(winner!==undefined){
      audio.current.stopMusic(.18);
      audio.current.play("victory");
    }
  },[winner]);
  useEffect(()=>{
    // The server closes after results. Let the victory cue finish there.
    if(client.status==="disconnected"&&winner===undefined)audio.current.dispose();
  },[client.status,winner]);
  // Gallery fixtures simulate a connection but have no live game ID.
  const exchangeOpen=ready&&!!state&&!demo&&client.status==="connected"&&!!client.gameId&&
    winner===undefined&&(!active||active.type==="suit_collected")&&hudRequest!==null&&trading;
  useEffect(()=>{void audio.current.setExchangeOpen(exchangeOpen)},[exchangeOpen]);
  const previous=useRef<number|null>(null);
  useEffect(()=>{
    const current=state?.current_player_index;
    if(current===undefined)return;
    if(demo){previous.current=null;setTurn(1)}
    else {
      if(previous.current!==null&&current!==previous.current)setTurn(t=>t+1);
      previous.current=current;
    }
    setInspect(null);
    setAiCast(false);
    // The server decides CPU actions. This anticipatory pose is visual only.
    const entering=!demo&&!active&&winner===undefined&&(cpu||request?.type==="PRE_ROLL");
    setHandoff(entering);
    if(!entering)return;
    const enter=cpuWindup.current=gameClock.setTimeout(()=>{setHandoff(false);if(cpu)setAiCast(true)},cpu?220:420);
    const timeout=gameClock.setTimeout(()=>setAiCast(false),950);
    return ()=>{gameClock.clearTimeout(enter);gameClock.clearTimeout(timeout)};
  },[state?.current_player_index,demo,winner]);
  if(!state)return null;
  const buying=request?.type==="BUY_SHOP"||request?.type==="FORCED_BUYOUT";
  const landingId=!landing&&!overview&&!casting&&(request?.type==="CONFIRM_STOP"||buying)
    ? Number(request.data.square_id):null;
  const sq=selection||active||!ready||investment?.phase==="amount"?null:
    investment?investment.square:state.board.squares.find(s=>s.id===(inspect??landingId));
  const current=state.players[state.current_player_index];
  const status=demo?(client.status==="connecting"?"Joining match…":undefined):
    !active&&!casting&&!inspect&&handoff?(cpu?"Player "+current?.player_id+"’s turn":"Your turn"):undefined;
  return <>
    <div className="court-stage" ref={host}/>
    <div className="court-wash"/>
    <CourtNotice client={client}/>
    {ready && active && tour.active && <Growth key={active.requestId} presentation={active}
      index={index} playerId={client.playerId} onAdvance={()=>{
        if(tour.last)session.onPurchaseComplete();
        else {
          audio.current.play("step");
          setVisit({id:active.requestId,index:index+1});
        }
      }}/>}
    {ready&&<TrodainHud state={state} casting={casting} request={hudRequest} playerId={demo?null:client.playerId}
      buyerId={active?.type==="shop_purchase"?Number(active.data.buyer_id??active.playerId):
        purchased||(!active&&pending?.type==="LIQUIDATION"&&!client.responsePending)?pending?.player_id:undefined}
      investment={investment} stockOffer={stockOffer} draw={(canvas,id)=>scene.current?.illustrate(canvas,id)}
      baseRent={rent} rent={(s,sq)=>adjustedRent(sq,rent(s,sq))} capital={session.capital} onBack={session.backFromSale}
      onSubmit={submit} onStart={demo?()=>{
        audio.current.enable(sound);
        void audio.current.startMusic();
        audio.current.play("enter");
        setOverview(false);setInspect(null);onStart()
      }:undefined}
      turn={demo?undefined:turn} busy={busy} status={status}
      overview={overview} onOverview={()=>{setInspect(null);scene.current?.map(!overview);setOverview(!overview)}}
      onReset={()=>{scene.current?.reset();setOverview(false);setInspect(null)}}
      sound={sound} onSound={()=>{audio.current.enable(!sound);audio.current.play("click");setSound(!sound)}}
      onZoom={n=>scene.current?.magnify(n)}/>}
    {sq?.type==="SHOP"?<ShopInfo state={state} playerId={demo?null:client.playerId} square={sq} rent={rent(state,sq)}
      investing={!!investment}
      capital={investment?.offer?.square.id===sq.id?investment.offer.capital:session.capital(state,sq)}
      buying={buying&&inspect===null} draw={(canvas,id)=>scene.current?.illustrate(canvas,id)}
      dismiss={inspect!==null?()=>setInspect(null):undefined}/>:
      sq&&inspect!==null&&<button className="court-details" onClick={()=>setInspect(null)}>
        <strong>{readableType(sq.suit??sq.type)} #{sq.id}</strong><span aria-hidden="true">×</span>
      </button>}
    <TrodainDie winding={winding||(!active&&aiCast)} dice={dice} showSettled={showCounter} cpu={cpu}
      onRelease={winding&&!client.responsePending?release:undefined}/>
    {!ready&&<div className="court-loader" role="status">
      <span>♜</span><strong>{courtName}</strong>
      {fail?<><p>Couldn’t load the courtyard. Check WebGL and reload.</p><button onClick={()=>location.reload()}>Retry</button></>:<i/>}
    </div>}
  </>
}
