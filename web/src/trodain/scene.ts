import * as T from "three";
import { SHOTS, GAME_FOV, STEP_MS, blend, frameDelta, shopSlide, heightAt, type Shot } from "./camera";
import { addAmbience } from "./ambience";
import type { GameState, SquareInfo } from "../protocol";
import {
  BOARD_HEIGHT, BOARD_OFFSET_Z, type Assets, type Tile, loadModels, instantiate, makeTile, updateTile, clearPiece, ownerColors,
} from "./models";

export interface Frame {
  shot: Shot;
  winner: number | null | undefined;
  state: GameState;
  rent: (state:GameState,square:SquareInfo)=>number;
  demo: boolean;
  eligible: ReadonlySet<number>;
  paths: ReadonlyMap<number,string>;
  selecting: boolean;
  chosen?: ReadonlySet<number>;
  selected: number|null;
  focusDistrict: number|null;
  pick: (id:number,confirm:boolean)=>void;
  step: ()=>void;
}

type Knight = {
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
  canvas.setAttribute("aria-label","Castle Trodain 3D board");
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
  scene.background=new T.Color("#a2c8d4");
  const mist=new T.Fog("#abc4ce",32,110);
  scene.fog=mist;
  scene.add(new T.HemisphereLight(0xfff9f5,0xb6c7e9,1.89),light);
  const fill=new T.DirectionalLight(0xc3d8ff,.5);
  fill.position.set(15,7,-18);scene.add(fill);
  host.append(canvas);
  const tiles=new Map<number,Tile>(),pawns=new Map<number,Knight>();
  const occupied=new Set<number>();
  const accents=new Set<number>();
  let needsPaint=true, lastHover:number|null=null;
  let portraitRequest:{target:HTMLCanvasElement;id:number}|null=null;
  let lastShadow=0,wasMoving=false;
  let growthStart=0;
  const pointer=anchor("court-pointer");
  pointer.hidden=true;
  const reduced=window.matchMedia("(prefers-reduced-motion: reduce)");
  let frame=initial,assets:Assets|undefined,disposed=false,raf=0,last=0;
  let animateCourt: ReturnType<typeof addAmbience> | undefined;
  const keys=new Map<number,HTMLElement>();
  let hover:number|null=null,overview=false,zoom=1,manual=false,focus=!initial.demo;
  let w=1,h=1,vertical=0,angle=0,fov=0;
  const center=new T.Vector3(),pan=new T.Vector3(),goal=new T.Vector3();
  const controls=new AbortController();
  const resize=new ResizeObserver(()=>{
    w=Math.max(host.clientWidth,1);h=Math.max(host.clientHeight,1);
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
  function newKnight(id:number) {
    const group=new T.Group();
    const figure=instantiate(assets!,"pawn",ownerColors[id]);
    const ring=new T.Mesh(new T.RingGeometry(.48,.61,32),new T.MeshBasicMaterial({color:0xffdf77}));
    ring.rotation.x=-Math.PI/2;ring.position.y=.012;
    group.add(figure,ring);
    scene.add(group);
    return {group,figure,ring,size:1,crowded:false,from:new T.Vector3(),to:new T.Vector3(),began:0,square:-1};
  }

  function update(next:Frame) {
    const prev=frame;
    if(prev.shot!==next.shot||prev.selected!==next.selected) {
      growthStart=next.shot==="growth"?performance.now():0;
      if(prev.shot==="growth"&&prev.selected!==null) {
        const old=tiles.get(prev.selected);
        if(old?.piece&&!old.birth)old.piece.scale.y=1;
      }
    }
    frame=next;
    if(!assets) return;
    const {state}=frame;
    const active=state.players[state.current_player_index];
    if(next.selecting&&!prev.selecting){manual=false;zoom=1}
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
    if(frame.state===prev.state && tiles.size) return;
    for(const sq of state.board.squares) {
      let tile=tiles.get(sq.id);
      if(!tile) {
        tile=makeTile();
        tiles.set(sq.id,tile);
        scene.add(tile.group);
      }
      if(updateTile(tile,assets,sq,frame.rent(state,sq),next.demo===prev.demo))renderer.shadowMap.needsUpdate=true;
    }
    occupied.clear();
    for(const player of state.players) {
      const id=player.player_id;
      const pawn=pawns.get(id)??newKnight(id);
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
      if(crowded){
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
        pawn.began=hop?performance.now():0;
        pawn.from.copy(hop?pawn.group.position:dest);
        pawn.to.copy(dest);
        if(hop) frame.step();
      }
      pawn.square=player.position;
      pawn.size=crowded?.76:isActive?1.1:.87;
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
    if(e.button!==0)return;
    drag={x:e.clientX,y:e.clientY,start:center.clone(),id:e.pointerId};
    canvas.setPointerCapture(e.pointerId);
  },controls);
  canvas.addEventListener("pointermove",e=>{
    if(drag) {
      const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
      if(dx*dx+dy*dy<20)return;
      manual=true;
      pan.set(clamp(drag.start.x-dx*vertical/h,-22,22),drag.start.y,clamp(drag.start.z-dy*vertical/h/Math.sin(angle),-27,21));
      canvas.style.cursor="grabbing";return;
    }
    hover=hit(e);canvas.style.cursor=hover!==null?"pointer":"grab";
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
  canvas.addEventListener("pointerleave",()=>{hover=null},controls);
  function magnify(factor:number) {zoom=clamp(zoom*factor,.72,3.1)}
  canvas.addEventListener("wheel",e=>{
    e.preventDefault();magnify(Math.exp(-clamp(e.deltaY,-100,100)*.002));
  },{passive:false,signal:controls.signal});

  function tick(now:number) {
    if(disposed)return;
    raf=requestAnimationFrame(tick);
    if(document.hidden||now<=last)return;
    const dt=frameDelta(now,last);
    const t=now*.001;
    last=now;
    if(!reduced.matches)animateCourt?.(t);
    const cursor=frame.shot==="cursor"||frame.shot==="growth";
    const shiftBlend=reduced.matches?1:shopSlide(dt);
    if(hover!==lastHover)needsPaint=true;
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
        }else if(growthStart&&frame.selected===id){
          const v=clamp((now-growthStart-170)/420,0,1);
          tile.piece.scale.y=reduced.matches?1:1+.08*Math.sin(Math.PI*v);
          if(v===1)growthStart=0;else moving=true;
        }
      }
      if(needsPaint) {
        const sq=frame.state.board.squares[id];
        const accent=frame.eligible.has(id)||(frame.focusDistrict!==null&&sq.property_district===frame.focusDistrict);
        const inactive=frame.selecting&&!frame.eligible.has(id);
        const highlight=!inactive&&(accent||hover===id||frame.selected===id);
        tile.surface.material.color.set(inactive?0x747b91:frame.chosen?.has(id)?0xafffbd:0xffffff);
        tile.border.color.set(inactive?0x303853:highlight?0xffe486:tile.edge);
        tile.border.emissive.set(frame.chosen?.has(id)?0x2dff78:highlight?0xffb431:0);
        if(accent && frame.selected!==id)accents.add(id);
        else tile.border.emissiveIntensity=frame.selected===id?1:.26;
      }
      if(tile.piece) {
        const small=!mapView&&!tile.spin&&occupied.has(id);
        const shift=small?-.21:0;
        tile.piece.position.x+= (shift-tile.piece.position.x)*shiftBlend;
      }
    }
    needsPaint=false;
    lastHover=hover;
    const pulse=.65+(reduced.matches?0:.32*Math.sin(t*5));
    for(const id of accents)tiles.get(id)!.border.emissiveIntensity=pulse;
    for(const [id,pawn] of pawns){
      const f=reduced.matches||!pawn.began?1:clamp((now-pawn.began)/STEP_MS,0,1);
      pawn.group.position.lerpVectors(pawn.from,pawn.to,f*f*(3-2*f));
      pawn.group.position.y+=Math.sin(Math.PI*f)*1.48;
      const active=pawn===current&&follow&&!cursor;
      const size=active?1.78:clearPrices?pawn.size*.72:pawn.size;
      const magnitude=T.MathUtils.lerp(pawn.group.scale.x,size,reduced.matches?1:blend(.63,dt));
      pawn.group.scale.setScalar(magnitude);
      if(active&&pawn.crowded)pawn.group.position.z+=.06;
      if(clearPrices)pawn.group.position.z-=pawn.crowded ? .74 : .62;
      pawn.figure.rotation.z=Math.sin(f*Math.PI)*.19*Math.sign(pawn.from.x-pawn.to.x);
      const winding=active&&frame.shot==="dice";
      pawn.figure.rotation.x=T.MathUtils.lerp(pawn.figure.rotation.x,winding?-.31:0,reduced.matches?1:blend(.72,dt));
      pawn.figure.rotation.y=reduced.matches?0:Math.sin(t*1.6+id)*.14;
      pawn.ring.scale.setScalar((active?.84:1)*(1+(reduced.matches?0:.045*Math.sin(t*4))));
      if(f<1)moving=true;
    }
    const portrait=w/h<=1.3||w<780;
    const targetAngle=(overview?82:focus?shot.elevation:48)*Math.PI/180;
    // Reserve the UI footprint without rotating the route. The title tableau
    // and price check use a long lens. Live play uses a 35 degree perspective.
    const top=portrait&&!follow?(frame.demo?Math.min(h*.29,166):frame.selecting?Math.min(h*.35,242):Math.min(h*.32,220)):0;
    const bottom=portrait&&!follow?(frame.demo?86:103):0;
    const left=portrait?0:frame.selecting?Math.min(408,w*.33):
      overview&&!frame.demo?clamp(w*.26,230,425)+w*.06:mapView?Math.min(326,w*.258):0;
    const right=portrait||!mapView?0:!frame.demo?(overview?0:clamp(w*.30,250,550)+w*.072):
      Math.min(360,Math.max(257,w*.232));
    const freeHeight=Math.max(1,h-top-bottom);
    const targetFov=follow?GAME_FOV:3;
    const span=follow?Math.max(heightAt(shot.distance,GAME_FOV),17.6*h/w):
      Math.max((mapView?40:43)*h/freeHeight,(mapView?40:44)*h/(w-right-left));
    const scale=span/zoom;
    if(manual)goal.copy(pan);
    else if(follow&&current){
      const subject=frame.shot==="exchange"?point.set(0,BOARD_HEIGHT,BOARD_OFFSET_Z):
        cursor&&frame.selected!==null?tiles.get(frame.selected)!.group.position:current.group.position;
      goal.set(subject.x,BOARD_HEIGHT+.15+shot.lift*Math.cos(targetAngle),
        subject.z-shot.lift*Math.sin(targetAngle));
    } else {
      const offset=(bottom-top)*scale/(2*h*Math.sin(targetAngle));
      goal.set((right-left)*scale/(2*h),mapView?BOARD_HEIGHT:0,(mapView?BOARD_OFFSET_Z:-17.4)+offset);
    }
    const instant=!vertical||reduced.matches;
    // Preserve the reference tracking half-life. Short single-press casts
    // have a bounded transition so the lowered composition reaches the die.
    const casting=follow&&frame.shot==="dice";
    const mix=instant?1:blend(manual?.55:casting?.63:follow?shot.retention:.75,dt);
    center.lerp(goal,mix);
    vertical=T.MathUtils.lerp(vertical,scale,mix);
    angle=T.MathUtils.lerp(angle,targetAngle,mix);
    fov=T.MathUtils.lerp(fov,targetFov,mix);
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
    const singled=cursor&&frame.selected!==null?tiles.get(frame.selected):null;
    if(pointer.hidden===Boolean(singled))pointer.hidden=!singled;
    if(singled){
      const pos=singled.group.position;
      place(pointer,pos.x,pos.y+2.9,pos.z-(frame.shot==="growth"?1.55:.85));
    }
    // A portrait and the regular pass share one animation callback. WebGL's
    // framebuffer must be copied before the main camera overwrites it.
    if(portraitRequest){
      const {target,id}=portraitRequest;
      portraitRequest=null;
      if(target.isConnected) drawPortrait(target,id);
    }
    if(moving||wasMoving||(!reduced.matches&&now-lastShadow>=230))renderer.shadowMap.needsUpdate=true;
    if(renderer.shadowMap.needsUpdate)lastShadow=now;
    wasMoving=moving;
    renderer.render(scene,camera);
  }

  function release(resources:Assets) {
    const geometry=new Set<T.BufferGeometry>(),materials=new Set<T.Material>(),textures=new Set<T.Texture>();
    function collect(o:T.Object3D) {
      if(o instanceof T.Mesh) {
        geometry.add(o.geometry);materials.add(o.material);
        if(o.material.map)textures.add(o.material.map);
      }
    }
    resources.forEach(model=>model.traverse(collect));
    scene.traverse(collect);
    for(const set of [geometry,materials,textures])set.forEach(item=>item.dispose());
  }
  loadModels().then(models=>{
    if(disposed){release(models);return;}
    assets=models;
    // Draw the opaque board first so the GPU can reject obscured scenery.
    models.get("courtyard")!.renderOrder=3;
    models.get("castle")!.renderOrder=2;
    scene.add(models.get("courtyard")!,models.get("castle")!);
    animateCourt=addAmbience(scene,models);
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
    map(enabled:boolean){overview=enabled;manual=false;zoom=1},
    reset(){manual=false;focus=!frame.demo;overview=false;zoom=1},
    dispose(){
      disposed=true;
      controls.abort();resize.disconnect();cancelAnimationFrame(raf);
      if(assets)release(assets);
      light.shadow.dispose();renderer.dispose();host.replaceChildren();
    },
  };
}
