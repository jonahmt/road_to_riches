import { selectedWorld, squareModel, courtName } from "../atlas/catalog.ts";
import { animateRealm } from "../atlas/environment.ts";
import { gameClock } from "./gameClock";
import * as T from "three";
import { SHOTS, GAME_FOV, STEP_MS, OPENING_ANGLE, openingFrame, districtFrame, blend, frameDelta, shopSlide, heightAt, type Shot } from "./camera";
import { addAmbience } from "./ambience";
import { changedActor, createTileHover } from "./tileHover";
import { obscuresRent, transferredDistrict, visitPrices, visitProgress, type PurchaseVisit } from "./shopReveal";
import "./shopReveal.css";
import type { GameState, SquareInfo } from "../protocol";
import {
  BOARD_HEIGHT, BOARD_OFFSET_Z, type Assets, type Tile, loadModels, loadPiece, instantiate, makeTile, updateTile, clearPiece, ownerColors, characters, bankSlot, bankRow, BANK_MAP_SIZE,
} from "./models";

export interface Frame {
  shot: Shot;
  growth?: PurchaseVisit;
  investment?: "select" | "amount";
  investmentResult?: { id:string; squareId:number; oldPrice:number; newPrice:number; oldValue?:number };
  winner: number | null | undefined;
  state: GameState;
  rent: (state:GameState,square:SquareInfo)=>number;
  demo: boolean;
  eligible: ReadonlySet<number>;
  paths: ReadonlyMap<number,string>;
  aiDestination?: number;
  selecting: boolean;
  chosen?: ReadonlySet<number>;
  selected: number|null;
  focusDistrict: number|null;
  pick: (id:number,confirm:boolean)=>void;
  step: ()=>void;
}

const investmentReveal={step:0,revealMs:500,pulseMs:850};

type Pawn = {
  group:T.Group; figure:T.Group; ring:T.Mesh<T.RingGeometry,T.MeshBasicMaterial>;
  size:number; crowded:boolean; from:T.Vector3; to:T.Vector3; began:number; square:number;
};

const clamp=T.MathUtils.clamp;
const up=new T.Vector3(0,1,0);
const ground=new T.Plane(up,-BOARD_HEIGHT-.12);
const point=new T.Vector3();

export function createCourt(host:HTMLElement,initial:Frame,onReady:()=>void,onFailure:(msg:string)=>void) {
  const renderer=new T.WebGLRenderer({antialias:true,alpha:false,powerPreference:"high-performance"});
  const canvas=renderer.domElement;
  const world=selectedWorld();
  canvas.setAttribute("aria-label",courtName+" 3D board");
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.75));
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFShadowMap;
  renderer.shadowMap.autoUpdate=false;
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(GAME_FOV,1,.5,2400);
  const light=new T.DirectionalLight(0xffefcf,2.05);
  light.position.set(-19,48,11);
  light.castShadow=true;
  Object.assign(light.shadow.camera,{left:-36,right:36,top:36,bottom:-36,near:.5,far:105});
  light.shadow.mapSize.set(2048,2048);
  light.shadow.normalBias=.028;
  light.shadow.bias=-.00014;
  light.shadow.radius=3;
  scene.background=new T.Color(world?.[2]??"#a2c8d4");
  const mist=new T.Fog(world?.[2]??"#abc4ce",32,110);
  scene.fog=mist;
  scene.add(new T.HemisphereLight(0xfff9f5,0xb6c7e9,1.89),light);
  const fill=new T.DirectionalLight(0xc3d8ff,.5);
  fill.position.set(15,7,-18);scene.add(fill);
  host.append(canvas);
  const tiles=new Map<number,Tile>(),pawns=new Map<number,Pawn>();
  const occupied=new Set<number>();
  const accents=new Set<number>();
  let needsPaint=true, lastHover:number|null=null;
  let portraitRequest:{target:HTMLCanvasElement;id:number}|null=null;
  let lastShadow=0,wasMoving=false;
  let growthStart=0, revealed=-1, holdUntil=0, heldDistrict:number|null=null;
  let angleForGrowth:number=SHOTS.growth.elevation;
  const departure=new T.Vector3();
  const flash=anchor("shop-flash");
  flash.setAttribute("aria-hidden","true");
  flash.hidden=true;
  for(let i=0;i<16;i++) {
    const star=document.createElement("b");
    const theta=i*Math.PI/8;
    const distance=65+23*Math.sin(i*4);
    star.style.setProperty("--x",Math.cos(theta)*distance+"%");
    star.style.setProperty("--y",Math.sin(theta)*distance*.72-32+"%");
    star.style.setProperty("--delay",i*7%15/100+"s");
    star.style.setProperty("--width",(5+i*5%9)+"%");
    flash.append(star);
  }
  const pointer=anchor("court-pointer");
  pointer.hidden=true;
  const brackets=anchor("court-brackets");
  brackets.hidden=true;
  const reduced=window.matchMedia("(prefers-reduced-motion: reduce)");
  let frame=initial,assets:Assets|undefined,disposed=false,raf=0,last=0,lastWall=0;
  let animateCourt: ReturnType<typeof addAmbience> | undefined;
  const keys=new Map<number,HTMLElement>();
  let overview=false,zoom=1,manual=false,focus=!initial.demo;
  let w=1,h=1,vertical=0,angle=0,fov=0;
  let opening=openingFrame(w,h);
  let district:ReturnType<typeof districtFrame>=null;
  const center=new T.Vector3(),pan=new T.Vector3(),goal=new T.Vector3();
  const controls=new AbortController();
  const hover=createTileHover(canvas,controls.signal);
  const resize=new ResizeObserver(()=>{
    hover.clear();
    w=Math.max(host.clientWidth,1);h=Math.max(host.clientHeight,1);
    opening=openingFrame(w,h);
    renderer.setSize(w,h,false);
  });
  resize.observe(host);

  function anchor(cls:string) {
    const el=document.createElement("i");
    el.className="court-anchor "+cls;
    host.append(el);
    return el;
  }
  function place(el:HTMLElement,x:number,y:number,z:number) {
    point.set(x,y,z).project(camera);
    const transform="translate("+Math.round((point.x+1)*w/2)+"px,"+Math.round((1-point.y)*h/2)+"px)";
    if(el.style.transform!==transform)el.style.transform=transform;
  }
  function newPawn(id:number) {
    const group=new T.Group();
    const figure=instantiate(assets!,characters[id],ownerColors[id]);
    const ring=new T.Mesh(new T.RingGeometry(.48,.61,32),new T.MeshBasicMaterial({color:0xffdf77}));
    ring.rotation.x=-Math.PI/2;ring.position.y=.012;
    group.add(figure,ring);
    scene.add(group);
    return {group,figure,ring,size:1,crowded:false,from:new T.Vector3(),to:new T.Vector3(),began:0,square:-1};
  }

  const pending=new Set<string>();
  function requestModel(name:string) {
    if(pending.has(name))return;
    pending.add(name);
    loadPiece(name,controls.signal).then(model=>{
      if(disposed){
        model.traverse(o=>{if(o instanceof T.Mesh){o.geometry.dispose();o.material.dispose();}});
        return;
      }
      assets!.set(name,model);
      paintShops(false);
    }).catch(error=>{
      if(!disposed)console.warn("Special square art unavailable",name,error);
    }).finally(()=>pending.delete(name));
  }

  function paintShops(animate:boolean) {
    if(!assets)return;
    const {state,growth}=frame;
    const prices=growth&&visitPrices(state,growth,revealed,frame.rent);
    for(const sq of state.board.squares) {
      const model=squareModel(sq);
      if(model&&!assets.has(model))requestModel(model);
      let tile=tiles.get(sq.id);
      if(!tile) {
        tile=makeTile();
        tiles.set(sq.id,tile);
        scene.add(tile.group);
      } else if(heldDistrict!==null&&sq.property_district===heldDistrict)continue;
      const result=frame.investmentResult;
      const staged=result?.squareId===sq.id && revealed<0 ? {
        rankRent:result.oldValue == null ? result.oldPrice : frame.rent(state,{...sq,shop_current_value:result.oldValue}),
        price:result.oldPrice,
      } : prices?.get(sq.id);
      const rent=staged?.rankRent??frame.rent(state,sq);
      if(updateTile(tile,assets,sq,rent,animate&&!staged,staged?.price))renderer.shadowMap.needsUpdate=true;
    }
    angleForGrowth=SHOTS.growth.elevation;
    const focus=(growth||frame.investmentResult)&&frame.selected!==null&&tiles.get(frame.selected);
    if(focus)for(const tile of tiles.values()) {
      const pos=tile.group.position, target=focus.group.position;
      if(obscuresRent(target,pos,tile.model))angleForGrowth=77;
    }
  }

  function update(next:Frame) {
    const prev=frame;
    frame=next;
    if(!assets) return;
    const {state}=frame;
    if(changedActor(prev.state,state)||prev.shot!==next.shot||prev.selecting!==next.selecting||
       (next.selecting&&prev.selected!==next.selected))hover.clear();
    if(!tiles.size||state!==prev.state||prev.focusDistrict!==next.focusDistrict) {
      district=next.focusDistrict===null?null:districtFrame(state.board.squares.filter(sq=>
        sq.type==="SHOP"&&sq.property_district===next.focusDistrict));
    }
    const visitChanged=next.growth?.id!==prev.growth?.id||next.growth?.step!==prev.growth?.step||
      next.investmentResult?.id!==prev.investmentResult?.id||!tiles.size;
    if(visitChanged) {
      flash.hidden=true;
      heldDistrict=null;
      growthStart=gameClock.now();
      departure.copy(center);
      if(next.growth||next.investmentResult){
        manual=overview=false;zoom=1;drag=null;hover.clear();
        revealed=next.growth?next.growth.step-(next.growth.revealMs>0?1:0):-1;
      }
    }else if(!next.growth&&state!==prev.state&&!next.demo&&!prev.demo) {
      const district=transferredDistrict(prev.state,state);
      if(district!==null){heldDistrict=district;holdUntil=gameClock.now()+140}
    }
    const active=state.players[state.current_player_index];
    if(next.selecting&&!prev.selecting){manual=false;zoom=1}
    if(next.investment&&(prev.selected!==next.selected||next.investment!==prev.investment)) {
      manual=overview=false;drag=null;zoom=1;hover.clear();
    }
    if(next.shot==="dice"&&prev.shot!=="dice"&&!overview){manual=false;zoom=1}
    if(next.demo!==prev.demo) {
      manual=false; focus=!next.demo; overview=false;zoom=1;
    }
    needsPaint=true;
    for(const [id,key] of keys) {
      if(!frame.paths.has(id)){key.remove();keys.delete(id)}
    }
    for(const [id,label] of frame.paths) {
      const key=keys.get(id)??anchor("court-route");
      key.classList.toggle("court-route-muted", frame.aiDestination!==undefined && frame.aiDestination!==id);
      key.classList.toggle("court-route-chosen", frame.aiDestination===id);
      const back=!frame.eligible.has(id);
      if(key.dataset.label===label && key.classList.contains("court-back")===back)continue;
      key.dataset.label=label;
      key.classList.toggle("court-back",back);
      const cap=key.firstElementChild??key.appendChild(document.createElement("kbd"));
      const chord=label.split("").sort((a,b)=>Number("WS".includes(b))-Number("WS".includes(a))).join("+");
      cap.textContent=back?"↶ "+chord:chord;
      const dx=Number(label.includes("D"))-Number(label.includes("A"));
      const dz=Number(label.includes("S"))-Number(label.includes("W"));
      key.style.setProperty("--dir",Math.atan2(dz,dx)+"rad");
      key.setAttribute("aria-hidden","true");
      keys.set(id,key);
    }
    if(visitChanged||frame.state!==prev.state)paintShops(next.demo===prev.demo);
    if(frame.state===prev.state && pawns.size) return;
    occupied.clear();
    for(const player of state.players) {
      const id=player.player_id;
      const pawn=pawns.get(id)??newPawn(id);
      pawns.set(id,pawn);
      if(pawn.group.visible===player.bankrupt)renderer.shadowMap.needsUpdate=true;
      pawn.group.visible=!player.bankrupt;
      if(!player.bankrupt)occupied.add(player.position);
      const square=tiles.get(player.position);
      if(!square)continue;
      const companions=state.players.filter(p=>p.position===player.position&&!p.bankrupt);
      const isActive=id===active?.player_id;
      const peers=companions.filter(p=>p.player_id!==active?.player_id);
      const index=peers.findIndex(p=>p.player_id===id);
      const crowded=companions.length>1;
      const dest=square.group.position.clone();
      dest.y+=.17;
      const slot=square.model==="bank"&&!player.bankrupt?bankSlot(companions.indexOf(player),companions.length):null;
      if(slot){
        dest.x+=slot.x;
        dest.z+=slot.z;
      } else if(crowded){
        if(isActive) dest.z+=.96;
        else {
          dest.x+=index%2===0?-1.34:1.34;
          dest.z+=index>1?.88:-.16;
        }
      } else {
        dest.x+=isActive&&!next.demo?1.01:1.25;
        dest.z+=isActive&&!next.demo?.68:.46;
      }
      if(pawn.to.distanceToSquared(dest)>.0001) {
        renderer.shadowMap.needsUpdate=true;
        const hop=pawn.square!==-1&&next.demo===prev.demo&&pawn.square!==player.position;
        pawn.began=hop?gameClock.now():0;
        pawn.from.copy(hop?pawn.group.position:dest);
        pawn.to.copy(dest);
        if(hop) frame.step();
      }
      pawn.square=player.position;
      pawn.size=slot?.size??(crowded?.76:isActive?1.1:.87);
      pawn.crowded=crowded;
      pawn.ring.material.color.set(isActive?"#ffe187":ownerColors[id]);
      pawn.ring.visible=isActive||!crowded;
    }
  }

  const ray=new T.Raycaster(),pointerPos=new T.Vector2();
  function hit(e:PointerEvent) {
    ray.setFromCamera(pointerPos.set(2*e.offsetX/w-1,1-2*e.offsetY/h),camera);
    const pos=ray.ray.intersectPlane(ground,point);
    if(pos) for(const [id,tile] of tiles) {
      if(Math.abs(pos.x-tile.group.position.x)<2&&Math.abs(pos.z-tile.group.position.z)<2)return id;
    }
    return null;
  }

  let tap:{id:number;time:number}|null=null;
  let drag:{x:number;y:number;start:T.Vector3;id:number}|null=null;
  canvas.addEventListener("pointerdown",e=>{
    if(e.button!==0||frame.growth||frame.investmentResult||frame.investment==="amount")return;
    drag={x:e.clientX,y:e.clientY,start:center.clone(),id:e.pointerId};
    canvas.setPointerCapture(e.pointerId);
  },controls);
  canvas.addEventListener("pointermove",e=>{
    if(frame.growth||frame.investmentResult||frame.investment==="amount")return;
    if(drag) {
      const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
      if(dx*dx+dy*dy<20)return;
      if(hover.id!==null)hover.clear();
      manual=true;
      pan.set(clamp(drag.start.x-dx*vertical/h,-22,22),drag.start.y,clamp(drag.start.z-dy*vertical/h/Math.sin(angle),-27,21));
      canvas.style.cursor="grabbing";return;
    }
    hover.set(hit(e));
  },controls);
  canvas.addEventListener("pointerup",e=>{
    if(!drag||e.pointerId!==drag.id)return;
    const id=hit(e);
    if(id!==null&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<5){
      const confirm=frame.selecting&&tap?.id===id&&e.timeStamp-tap.time<440;
      tap=confirm||!frame.selecting?null:{id,time:e.timeStamp};
      frame.pick(id,confirm);
    }
    drag=null;canvas.style.cursor="grab";
  },controls);
  canvas.addEventListener("pointercancel",()=>{drag=null},controls);
  function magnify(factor:number) {
    if(frame.growth||frame.investmentResult||frame.investment==="amount")return;
    hover.clear();
    zoom=clamp(zoom*factor,.72,3.1);
  }
  canvas.addEventListener("wheel",e=>{
    e.preventDefault();magnify(Math.exp(-clamp(e.deltaY,-100,100)*.002));
  },{passive:false,signal:controls.signal});

  function tick(wallTime:number) {
    if(disposed)return;
    raf=requestAnimationFrame(tick);
    const now=gameClock.now(wallTime);
    if(document.hidden||wallTime<=lastWall||now<=last)return;
    // Apply the long-frame limit to wall time. A normal 30 Hz frame at
    // double speed advances by 66.7 game milliseconds, including mid-frame changes.
    const dt=(now-last)*frameDelta(wallTime,lastWall)/(wallTime-lastWall);
    const t=now*.001;
    last=now;
    lastWall=wallTime;
    if(!reduced.matches)animateCourt?.(t);
    const cursor=frame.shot==="cursor"||frame.shot==="growth";
    const visit=frame.growth??(frame.investmentResult?investmentReveal:null);
    const elapsed=now-growthStart;
    const pulseTime=visit?elapsed-visit.revealMs:-1;
    if(heldDistrict!==null&&now>=holdUntil){
      heldDistrict=null;paintShops(true);
    }
    if(visit&&revealed<visit.step&&pulseTime>=0) {
      revealed=visit.step;
      paintShops(false);
    }
    const shining=visit&&pulseTime>=0&&pulseTime<visit.pulseMs&&!reduced.matches;
    const intensity=shining?(1-pulseTime/visit.pulseMs)**2:0;
    const shiftBlend=reduced.matches?1:shopSlide(dt);
    if(hover.id!==lastHover)needsPaint=true;
    if(needsPaint)accents.clear();
    const mapView=overview||(frame.selecting&&!cursor);
    const clearPrices=mapView||frame.shot==="growth";
    const player=frame.state.players[frame.state.current_player_index];
    const current=pawns.get(frame.winner??player?.player_id);
    const follow=focus&&!mapView;
    const shot=SHOTS[frame.shot];
    let moving=false;
    for(const [id,tile] of tiles){
      if(tile.piece) {
        if(tile.spin&&!reduced.matches) tile.piece.rotation.y=(t%8)*Math.PI/4;
        if(tile.birth>0) {
          const v=clamp((now-tile.birth)/460,0,1);
          tile.piece.scale.y=reduced.matches?1:1-Math.cos(v*5.4)*(1-v)**3;
          if(v===1)tile.birth=0;else moving=true;
        }
      }
      if(needsPaint) {
        const sq=frame.state.board.squares[id];
        const accent=frame.eligible.has(id)||(frame.focusDistrict!==null&&sq.property_district===frame.focusDistrict);
        const inactive=frame.selecting&&!frame.eligible.has(id);
        const highlight=!inactive&&(accent||hover.id===id||frame.selected===id);
        tile.surface.material.color.set(inactive?0x747b91:frame.chosen?.has(id)?0xafffbd:0xffffff);
        tile.border.color.set(inactive?0x303853:highlight?0xffe486:tile.edge);
        tile.border.emissive.set(frame.chosen?.has(id)?0x2dff78:highlight?0xffb431:0);
        if(accent && frame.selected!==id)accents.add(id);
        else tile.border.emissiveIntensity=frame.selected===id?1:.26;
        tile.surface.material.emissive.set(0);
      }
      if(visit&&frame.selected===id) {
        tile.border.emissiveIntensity=.82+intensity*3;
        tile.surface.material.emissive.setRGB(.57*intensity,.28*intensity,.015*intensity);
      }
      if(tile.piece) {
        const small=!mapView&&!tile.spin&&tile.model!=="bank"&&occupied.has(id);
        const shift=small?-.21:0;
        tile.piece.position.x+= (shift-tile.piece.position.x)*shiftBlend;
      }
    }
    needsPaint=false;
    lastHover=hover.id;
    const pulse=.65+(reduced.matches?0:.32*Math.sin(t*5));
    for(const id of accents)tiles.get(id)!.border.emissiveIntensity=pulse;
    for(const [id,pawn] of pawns){
      const f=reduced.matches||!pawn.began?1:clamp((now-pawn.began)/STEP_MS,0,1);
      pawn.group.position.lerpVectors(pawn.from,pawn.to,f*f*(3-2*f));
      pawn.group.position.y+=Math.sin(Math.PI*f)*1.48;
      const active=pawn===current&&follow&&!cursor;
      const atBank=tiles.get(pawn.square)?.model==="bank";
      const size=atBank?(clearPrices?BANK_MAP_SIZE:pawn.size):active?1.78:clearPrices?pawn.size*.72:pawn.size;
      // Never let a large arriving figure settle through the bank facade.
      const magnitude=T.MathUtils.lerp(pawn.group.scale.x,size,reduced.matches||atBank?1:blend(.63,dt));
      pawn.group.scale.setScalar(magnitude);
      if(atBank){
        pawn.group.position.z+=bankRow(size)-bankRow(pawn.size);
      }else{
        if(active&&pawn.crowded)pawn.group.position.z+=.06;
        if(clearPrices)pawn.group.position.z-=pawn.crowded ? .74 : .62;
      }
      pawn.figure.rotation.z=Math.sin(f*Math.PI)*.19*Math.sign(pawn.from.x-pawn.to.x);
      const winding=active&&!atBank&&frame.shot==="dice";
      pawn.figure.rotation.x=T.MathUtils.lerp(pawn.figure.rotation.x,winding?-.31:0,reduced.matches?1:blend(.72,dt));
      pawn.figure.rotation.y=reduced.matches?0:Math.sin(t*1.6+id)*.14;
      pawn.ring.scale.setScalar((atBank?.59:active?.84:1)*(1+(reduced.matches?0:.045*Math.sin(t*4))));
      if(f<1)moving=true;
    }
    const portrait=w/h<=1.3||w<780;
    const targetAngle=overview?82*Math.PI/180:focus?(visit?angleForGrowth:shot.elevation)*Math.PI/180:OPENING_ANGLE;
    // Only map and selection surveys use the long lens.
    const top=portrait&&!follow?(frame.demo?Math.min(h*.29,166):frame.selecting?Math.min(h*.35,242):Math.min(h*.32,220)):0;
    const bottom=portrait&&!follow?(frame.demo?86:103):0;
    const left=portrait?0:frame.selecting?Math.min(408,w*.33):
      overview&&!frame.demo?clamp(w*.26,230,425)+w*.06:mapView?Math.min(326,w*.258):0;
    const right=portrait||!mapView?0:!frame.demo?(overview?0:clamp(w*.30,250,550)+w*.072):
      Math.min(360,Math.max(257,w*.232));
    const freeHeight=Math.max(1,h-top-bottom);
    const targetFov=mapView?3:GAME_FOV;
    const span=district?district.span(w/h):follow?Math.max(heightAt(shot.distance,GAME_FOV),17.6*h/w):
      mapView?Math.max(40*h/freeHeight,40*h/(w-right-left)):opening.span;
    const scale=span/zoom;
    if(manual)goal.copy(pan);
    else if(follow&&current){
      const subject=district?point.set(district.x,BOARD_HEIGHT,district.z+BOARD_OFFSET_Z):
        frame.shot==="exchange"?point.set(0,BOARD_HEIGHT,BOARD_OFFSET_Z):
        cursor&&frame.selected!==null?tiles.get(frame.selected)!.group.position:current.group.position;
      const lift=district?Math.max(shot.lift,scale*.087):shot.lift;
      goal.set(subject.x,BOARD_HEIGHT+.15+lift*Math.cos(targetAngle),
        subject.z-lift*Math.sin(targetAngle));
    } else if(!mapView) {
      goal.set(0,BOARD_HEIGHT+opening.y,BOARD_OFFSET_Z+opening.z);
    } else {
      const offset=(bottom-top)*scale/(2*h*Math.sin(targetAngle));
      goal.set((right-left)*scale/(2*h),BOARD_HEIGHT,BOARD_OFFSET_Z+offset);
    }
    const instant=!vertical||reduced.matches;
    // Preserve the reference tracking half-life. Short single-press casts
    // have a bounded transition so the lowered composition reaches the die.
    const casting=follow&&frame.shot==="dice";
    const mix=instant?1:blend(manual?.55:casting?.63:follow?shot.retention:.75,dt);
    if(visit?.revealMs&&!instant)center.lerpVectors(departure,goal,visitProgress(elapsed,visit.revealMs));
    else center.lerp(goal,mix);
    vertical=T.MathUtils.lerp(vertical,scale,mix);
    angle=T.MathUtils.lerp(angle,targetAngle,mix);
    fov=T.MathUtils.lerp(fov,targetFov,mix);
    hover.observeCamera(center.x,center.y,center.z,vertical,angle,fov);
    const radius=vertical/heightAt(1,fov);
    camera.position.set(center.x,center.y+radius*Math.sin(angle),center.z+radius*Math.cos(angle));
    camera.lookAt(center);
    camera.aspect=w/h;camera.fov=fov;
    camera.near=Math.max(.5,radius-80);camera.far=radius+150;
    mist.near=radius+5;mist.far=radius+57;
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    for(const [id,el] of keys){
      const pos=tiles.get(id)!.group.position;
      const origin=current?.group.position??pos;
      if(el.hidden!==mapView)el.hidden=mapView;
      if(mapView)continue;
      const dx=pos.x-origin.x,dz=pos.z-origin.z;
      const ratio=Math.min(.86,2.52/Math.hypot(dx,dz));
      place(el,origin.x+dx*ratio,pos.y+.88,origin.z+dz*ratio);
    }
    if(shining&&frame.selected!==null){
      const pos=tiles.get(frame.selected)!.group.position;
      if(flash.hidden){
        flash.style.setProperty("--duration",visit.pulseMs+"ms");
        flash.hidden=false;
      }
      flash.style.width=4*h/vertical+"px";
      place(flash,pos.x,pos.y+.7,pos.z);
    }else if(!flash.hidden)flash.hidden=true;
    const singled=frame.shot==="cursor"&&frame.selected!==null?tiles.get(frame.selected):null;
    pointer.hidden=!singled||!!frame.investment;
    brackets.hidden=!singled||frame.investment!=="select";
    if(singled){
      const pos=singled.group.position;
      if(!brackets.hidden){
        const size=4.25*h/vertical;
        brackets.style.width=size+"px";
        brackets.style.height=size*Math.sin(angle)+"px";
        brackets.style.color=ownerColors[player.player_id];
        place(brackets,pos.x,pos.y+.3,pos.z);
      }else if(!pointer.hidden)place(pointer,pos.x,pos.y+2.9,pos.z-.85);
    }
    // A portrait and the regular pass share one animation callback. WebGL's
    // framebuffer must be copied before the main camera overwrites it.
    if(portraitRequest){
      const {target,id}=portraitRequest;
      portraitRequest=null;
      if(target.isConnected) drawPortrait(target,id);
    }
    if(moving||wasMoving||(!reduced.matches&&wallTime-lastShadow>=230))renderer.shadowMap.needsUpdate=true;
    if(renderer.shadowMap.needsUpdate)lastShadow=wallTime;
    wasMoving=moving;
    renderer.render(scene,camera);
  }

  function release(resources:Assets) {
    const geometry=new Set<T.BufferGeometry>(),materials=new Set<T.Material>(),textures=new Set<T.Texture>();
    function collect(o:T.Object3D) {
      if(o instanceof T.Mesh||o instanceof T.Points) {
        geometry.add(o.geometry);materials.add(o.material);
        if(o.material.map)textures.add(o.material.map);
      }
    }
    resources.forEach(model=>model.traverse(collect));
    scene.traverse(collect);
    for(const set of [geometry,materials,textures])set.forEach(item=>item.dispose());
  }
  loadModels(world?.[0]).then(models=>{
    if(disposed){release(models);return;}
    assets=models;
    // Draw the opaque board first so the GPU can reject obscured scenery.
    if(world){
      const landscape=models.get("realm")!;
      landscape.renderOrder=3;
      scene.add(landscape);
      animateCourt=animateRealm(landscape,world[0]);
    }else{
      models.get("courtyard")!.renderOrder=3;
      models.get("castle")!.renderOrder=2;
      scene.add(models.get("courtyard")!,models.get("castle")!);
      animateCourt=addAmbience(scene,models);
    }
    focus=!frame.demo;
    update(frame);
    raf=requestAnimationFrame(tick);
    onReady();
  }).catch(e=>{if(!disposed)onFailure(String(e))});
  // Paint a small catalogue portrait on demand using the already loaded
  // shop. This costs one draw per inspection, without another WebGL context.
  function illustrate(target:HTMLCanvasElement,id:number){
    portraitRequest={target,id};
  }
  function drawPortrait(target:HTMLCanvasElement,id:number){
    const subject=tiles.get(id)?.piece?.children[0];
    if(!subject)return;
    const studio=new T.Scene();
    const copy=subject.clone();
    const bounds=new T.Box3().setFromObject(copy);
    const size=bounds.getSize(new T.Vector3());
    copy.position.sub(bounds.getCenter(new T.Vector3()));
    const height=Math.max(size.x*.98,size.y+size.z*.34)*1.08;
    const width=height*target.width/target.height;
    const lens=new T.OrthographicCamera(-width/2,width/2,height/2,-height/2,.1,50);
    lens.position.set(1.5,6,18);lens.lookAt(0,0,0);
    studio.background=new T.Color(0x192a42);
    const lamp=new T.DirectionalLight(0xfff1cd,2);
    lamp.position.set(-3,5,4);
    studio.add(copy,lamp,new T.HemisphereLight(0xfffbf4,0xc4d3fa,2));
    const dpr=renderer.getPixelRatio();
    renderer.setViewport(0,0,target.width/dpr,target.height/dpr);
    renderer.setScissor(0,0,target.width/dpr,target.height/dpr);
    renderer.setScissorTest(true);
    renderer.render(studio,lens);
    renderer.setScissorTest(false);
    target.getContext("2d")?.drawImage(canvas,0,canvas.height-target.height,target.width,target.height,0,0,target.width,target.height);
    renderer.setViewport(0,0,w,h);
  }
  return {
    update,magnify,illustrate,
    map(enabled:boolean){hover.clear();overview=enabled;manual=false;zoom=1},
    reset(){hover.clear();manual=false;focus=!frame.demo;overview=false;zoom=1},
    dispose(){
      disposed=true;
      controls.abort();resize.disconnect();cancelAnimationFrame(raf);
      if(assets)release(assets);
      light.shadow.dispose();renderer.dispose();host.replaceChildren();
    },
  };
}
