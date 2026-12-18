import * as T from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import type { GameState, SquareInfo } from "../protocol";
import sample from "../trodain/showcase.json";
import { currentShopRent } from "../shopQuotes";
import {
  inkWash, instantiate, loadModels, loadPiece, makeTile, updateTile, ownerColors,
  type Assets,
} from "../trodain/models";
import { live, models, modelTitle, type World } from "./catalog";
import { animateRealm } from "./environment";

export type Selection = {world: World; piece: string | null; view: number; tint: number};
export type Status = "loading" | "ready" | "failed";

function dispose(...roots: T.Object3D[]) {
  const resources = new Set<{dispose(): void}>();
  for (const root of roots) root.traverse(node => {
    if (node instanceof T.Mesh || node instanceof T.Points || node instanceof T.Line) {
      resources.add(node.geometry);
      resources.add(node.material);
      if (node.material.map) resources.add(node.material.map);
    }
  });
  resources.forEach(r => r.dispose());
}

// This is a display copy. The variant layout never reaches the server or match.
function exhibit(assets: Assets, varied: boolean) {
  const state = sample as unknown as GameState;
  const board = new T.Group();
  const placements = [16, 17, 4, 5, 7, 8, 10, 11, 13, 14, 1, 2];
  const spinning: T.Group[] = [];
  for (const original of state.board.squares) {
    const index = placements.indexOf(original.id);
    const sq = varied && index !== -1 ? {
      ...original, type: Object.keys(live)[index], suit: null, checkpoint_toll: 40,
    } : original;
    const tile = makeTile();
    updateTile(tile, assets, sq, currentShopRent(state, original), false);
    if(tile.spin && tile.piece) spinning.push(tile.piece);
    board.add(tile.group);
  }
  return {board, spinning};
}

function mountTile(slug: string, assets: Assets, tint: number) {
  const type = Object.entries(live).find(([, name]) => slug === name)?.[0];
  const dial = slug.startsWith("change-of-suit-");
  const sq: SquareInfo = {
    ...sample.board.squares[1] as unknown as SquareInfo, property_owner: tint < 0 ? null : tint,
    type: type ?? (dial ? "CHANGE_OF_SUIT" : modelTitle(slug).toUpperCase()),
    suit: dial ? slug.slice(15).toUpperCase() : null, custom_vars: tint < 0 ? {} :
      {backstreet_color:ownerColors[tint],doorway_color:ownerColors[tint]},
  };
  const tile = makeTile();
  if (!type && !dial) assets.set(sq.type.toLowerCase(), assets.get(slug)!);
  updateTile(tile, assets, sq, 0, false);
  tile.group.position.set(0,0,0);
  return tile.group;
}

function plinth(radius: number) {
  const root = new T.Group();
  const rings: [number, number, number, string][] = [
    [1.04,-.41,.06,"#aa7045"],[1.025,-.35,.21,"#10243e"],[1.02,-.14,.045,"#edba62"],
    [1,-.095,.095,"#244363"],[.962,0,.011,"#b9995d"],[.949,.011,.01,"#1f344c"],
  ];
  for(const [scale,y,h,color] of rings) {
    const cylinder = new T.Mesh(new T.CylinderGeometry(radius*scale,radius*scale,h,64),
      new T.MeshStandardMaterial({color,roughness:.76}));
    cylinder.position.y=y+h/2;
    cylinder.receiveShadow=true;
    root.add(cylinder);
  }
  return root;
}

function miniatures(slug:string, assets:Assets, view:number, tint:number) {
  const root = new T.Group();
  const collection = view === 0;
  if(view === 2) root.add(mountTile(slug,assets,tint));
  const focus = new T.Group();
  for(const k of collection ? [-1,0,1] : view === 1 ? [0] : []) {
    const index = (models.indexOf(slug)+models.length+k)%models.length;
    const hue = tint < 0 ? undefined : ownerColors[tint];
    const item = instantiate(assets,models[index],hue,hue);
    const bounds = new T.Box3().setFromObject(item);
    const c = bounds.getCenter(new T.Vector3());
    const size = bounds.getSize(new T.Vector3());
    item.position.set(-c.x,-bounds.min.y,-c.z);
    const mount = new T.Group();
    const group = k===0 ? focus : new T.Group();
    group.scale.setScalar(2.93 / Math.max(size.x,size.z,size.y*1.17));
    group.add(item);
    group.position.y=.03;
    mount.add(group,plinth(1.92));
    mount.position.set(k*4.04, k ? -.26 : 0, k ? -.85 : 0);
    mount.scale.setScalar(k ? .65 : 1);
    if(k) mount.rotation.y=-k*.31;
    root.add(mount);
  }
  return {root, tick(t:number) {
    if(view === 2)return;
    focus.rotation.y = Math.sin(.51*t)*.26;
    if (slug === "phoenix-feather" || slug === "spellbook")
      focus.position.y=.25+.11*Math.sin(1.55*t);
  }};
}

const clamp=T.MathUtils.clamp;

export function createStage(host: HTMLElement, status:(s:Status, canTint?:boolean)=>void) {
  const renderer=new T.WebGLRenderer({antialias:true,alpha:true,powerPreference:"high-performance"});
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFShadowMap;
  renderer.shadowMap.autoUpdate=false;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.65));
  const canvas=renderer.domElement;
  host.append(canvas);
  const camera=new T.PerspectiveCamera(34,1,.2,450);
  const scene=new T.Scene();
  const sun=new T.DirectionalLight(0xffecd3,2.21);
  const lamp=new T.HemisphereLight(0xfffafa,0xbecff0,1.93);
  const rim=new T.DirectionalLight(0xffe9c8,.83);
  rim.position.set(9,7,-17);
  sun.castShadow=true;
  sun.shadow.mapSize.set(2048,2048);
  sun.shadow.bias=-.00013;
  scene.add(sun,lamp,rim);

  let active:Selection|undefined, frame=0, w=1, h=1, time=0, previous=0, shadowTime=0;
  let yaw=0, tilt=0, zoom=1, motion=false, dirty=true, gone=false;
  let mounted:T.Group|undefined, pending:AbortController|undefined;
  let assets:Assets=new Map();
  let animate:((t:number)=>void)|undefined;
  const resize = new ResizeObserver(()=>{
    w=Math.max(host.clientWidth,1);
    h=Math.max(host.clientHeight,1);
    renderer.setSize(w,h,false);
    camera.aspect=w/h;
    dirty=true;
  });
  resize.observe(host);
  const events=new AbortController();
  let drag:{x:number;y:number}|null=null;
  canvas.addEventListener("pointerdown",e=>{
    drag={x:e.clientX,y:e.clientY};
    canvas.setPointerCapture(e.pointerId);
  },{signal:events.signal});
  canvas.addEventListener("lostpointercapture",()=>drag=null,{signal:events.signal});
  canvas.addEventListener("pointermove",e=>{
    if(!drag)return;
    const max=active?.piece ? Infinity : .62;
    yaw=clamp(yaw-(e.clientX-drag.x)*4/w,-max,max);
    tilt=clamp(tilt+(e.clientY-drag.y)*69/h,-26,43);
    drag={x:e.clientX,y:e.clientY};
    dirty=true;
  },{signal:events.signal});
  function magnify(factor:number) {
    zoom=clamp(zoom*factor,.79,active?.piece ? 1.92 : 2.8);
    dirty=true;
  }
  canvas.addEventListener("wheel",e=>{
    e.preventDefault();
    magnify(Math.exp(clamp(-e.deltaY*.002,-.22,.22)));
  },{signal:events.signal,passive:false});
  function reset() {yaw=tilt=0;zoom=1;dirty=true;}
  const target=new T.Vector3();
  function frameScene({piece,view,world}:Selection) {
    const ratio=w/h;
    const board=!piece && view!==0;
    const meridian=["sun-dunes","starfall","cloud-library","honeyvale","jungle-temple","sugar-isles"].includes(world[0]);
    const elevation=piece ? (view===2?58:view===1?23:34) : board ? 58 : meridian ? 32 :
      ["river-town","great-hall","clockwork","ski-resort","shrine","glasshouse","autumn-fair","toy-railway","opera"].includes(world[0])?39:31;
    const angle=T.MathUtils.degToRad(clamp(elevation+tilt,piece ? 9 : board ? 32 : 24,86));
    const distance=piece ? (view===0?12.7:view===1?9.65:10.85) * Math.max(1,(view===0?1.39:1.08)/ratio) :
      board ? 82*Math.max(1,1.14/ratio) : (meridian ? 88:82)*Math.max(.99,Math.min(1.94,1.48/ratio));
    const radius=distance/zoom;
    target.set(0,piece ? (view===2?.19:.81) : board ? 11.6 : 7.9, piece?0:board ? 4.0 : meridian?-5:-2.5);
    camera.position.set(Math.sin(yaw)*Math.cos(angle)*radius,Math.sin(angle)*radius,Math.cos(yaw)*Math.cos(angle)*radius).add(target);
    camera.lookAt(target);
    camera.fov=piece ? 32 : 34;
    camera.updateProjectionMatrix();
    if(scene.fog instanceof T.Fog) {
      scene.fog.near=radius+8;
      scene.fog.far=radius+79;
    }
  }
  function tick(now:number) {
    if(gone)return;
    frame=requestAnimationFrame(tick);
    const delta=Math.min(.06,(now-previous)*.001);
    previous=now;
    if (!active || !mounted || (!motion && !dirty)) return;
    if (motion) {
      time+=delta;
      animate?.(time);
      if(time-shadowTime>.21) {renderer.shadowMap.needsUpdate=true;shadowTime=time;}
    }
    if(dirty)frameScene(active);
    renderer.render(scene,camera);
    dirty=false;
  }
  frame=requestAnimationFrame(tick);
  function release(){
    if(mounted) {
      scene.remove(mounted);
      dispose(mounted,...assets.values());
    }
    assets=new Map();
    mounted=undefined;
    animate=undefined;
  }

  async function select(next:Selection) {
    pending?.abort();
    const controller=pending=new AbortController();
    const signal=controller.signal;
    const {world,piece,view,tint}=next;
    status("loading");
    const fresh:Assets=new Map();
    let ready=false;
    try {
      if(piece) {
        const i=models.indexOf(piece);
        const slugs=view===0?[models[(i+models.length-1)%models.length],piece,models[(i+1)%models.length]]:[piece];
        for(const slug of slugs) {
          fresh.set(slug,await loadPiece(slug,signal));
          if(signal.aborted)return;
        }
      } else {
        const res=await fetch("/atlas/realms/"+world[0]+".glb",{signal});
        if(!res.ok)throw new Error(world[1]);
        const {scene:landscape}=await new GLTFLoader().parseAsync(await res.arrayBuffer(),"");
        fresh.set("realm",landscape);
        if(signal.aborted)return;
        landscape.traverse(o=>{
          if(o instanceof T.Mesh){
            inkWash(o.material);o.castShadow=true;o.receiveShadow=true;
          }
        });
        if(view!==0){
          (await loadModels(false)).forEach((v,k)=>fresh.set(k,v));
          if(signal.aborted)return;
          if(view===2) {
            for(const slug of Object.values(live)) {
              fresh.set(slug,await loadPiece(slug,signal));
              if(signal.aborted)return;
            }
          }
        }
      }
      if(signal.aborted)return;
      release();
      if(active?.view!==view || active.piece!==piece || active.world!==world)reset();
      active=next;
      assets=fresh;
      mounted=new T.Group();
      scene.add(mounted);
      let canTint=false;
      if(piece) {
        assets.get(piece)!.traverse(o=>{
          if(o instanceof T.Mesh && ["Owner","Portal"].includes(o.material.name))canTint=true;
        });
        scene.background=null;
        scene.fog=null;
        const display=miniatures(piece,assets,view,tint);
        mounted.add(display.root);
        animate=display.tick;
        sun.position.set(-5,11,6);
        lamp.intensity=1.87;
        sun.intensity=2.32;
      } else {
        const landscape=assets.get("realm")!;
        mounted.add(landscape);
        scene.background=new T.Color(world[2]);
        scene.fog=new T.Fog(world[2],83,145);
        const amb=animateRealm(landscape,world[0]);
        const exhibitBoard=view ? exhibit(assets,view===2) : undefined;
        if(exhibitBoard) mounted.add(exhibitBoard.board);
        animate=t=>{
          amb(t);
          exhibitBoard?.spinning.forEach(group=>group.rotation.y=t*.8);
        };
        sun.position.set(-20,48,13);
        const night=["moon-garden","pirate-cove","starfall","crystal-forge","aurora"].includes(world[0]);
        lamp.intensity=night && !view ? 1.28 : 1.89;
        sun.intensity=night && !view ? 1.58 : 2.05;
      }
      const edge=piece?6.3:39;
      Object.assign(sun.shadow.camera,{left:-edge,right:edge,top:edge,bottom:-edge,near:.1,far:piece?29:125});
      sun.shadow.camera.updateProjectionMatrix();
      sun.shadow.normalBias=piece?.005:.028;
      renderer.shadowMap.needsUpdate=true;
      shadowTime=time=0;
      ready=dirty=true;
      animate(0);
      status("ready",canTint);
    }catch(error){
      if(!signal.aborted){console.error(error);status("failed");}
    }finally{
      if(!ready)dispose(...fresh.values());
    }
  }
  return {
    select, magnify, reset, setMotion(enabled:boolean){motion=enabled;dirty=true;},
    dispose(){
      gone=true;pending?.abort();events.abort();resize.disconnect();cancelAnimationFrame(frame);
      release();sun.shadow.dispose();renderer.dispose();canvas.remove();
    },
  };
}
