import { useEffect, useRef, useState } from "react";
import { worlds, family, models, modelTitle, readPlate, plateHash } from "./catalog";
import { createStage, type Status } from "./stage";
import { ownerColors } from "../trodain/models";
import { useScore } from "./useScore";
import "./atlas.css";

const marks = {
  prev: "M16 4 7 12l9 8",
  next: "m8 4 9 8-9 8",
  index: "M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z",
  sound: "M9 17V5l11-2v12m-11 2a3 3 0 1 1-3-3h3m11 1a3 3 0 1 1-3-3h3M9 9l11-2",
  more: "M5 12h14M12 5v14", less: "M5 12h14",
  reset: "M3 10a9 9 0 1 1 2 8M3 4v6h6",
  close: "M5 5l14 14M19 5 5 19",
  pause: "M8 5v14M16 5v14", play: "M6 4v16l14-8z",
  enter: "M5 19 19 5M6 5h13v13",
  world: "M3 19h18L14 6l-4 8-2-4zM13 8l2 2 1-1M7 5a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  box: "m3 7 9-5 9 5v10l-9 5-9-5zm0 0 9 5 9-5m-9 5v10",
};
function Mark({name}:{name:keyof typeof marks}){
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
    strokeLinejoin="round" strokeLinecap="round"><path d={marks[name]} /></svg>;
}
function Compass(){
  return <svg className="atlas-compass" aria-hidden="true" viewBox="0 0 60 60" fill="none" stroke="currentColor">
    <circle cx="30" cy="30" r="22"/><circle cx="30" cy="30" r="18" strokeDasharray="1 3"/>
    {Array.from({length:8},(_,i)=><g key={i} transform={"rotate("+i*45+" 30 30)"}>
      <path d={i%2?"M30 30 26 25 30 12 34 25Z":"M30 30 24 24 30 1 36 24Z"} fill="#16263c"/>
      <path d={i%2?"M30 30 26 25 30 12Z":"M30 30 24 24 30 1Z"} fill="currentColor"/>
    </g>)}
    <circle cx="30" cy="30" r="5.5" fill="#152e4b"/><circle cx="30" cy="30" r="2.4" fill="currentColor"/>
  </svg>;
}
const number = (n:number)=>String(n+1).padStart(2,"0");
const initial = readPlate(location.hash);
const swatches = ["Neutral","Blue","Red","Yellow","Green"];

export default function Atlas(){
  const host=useRef<HTMLDivElement>(null);
  const stage=useRef<ReturnType<typeof createStage>|null>(null);
  const modal=useRef<HTMLDialogElement>(null);
  const [mini,setMini]=useState(initial.mini);
  const [current,setCurrent]=useState(initial.current);
  const [piece,setPiece]=useState(initial.piece);
  const [view,setView]=useState(0);
  const [tint,setTint]=useState(-1);
  const [motion,setMotion]=useState(()=>!matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [status,setStatus]=useState<Status>("loading");
  const [tintable,setTintable]=useState(false);
  const [retry,setRetry]=useState(0);
  const [picker,setPicker]=useState(false);
  const [cursor,setCursor]=useState(0);
  const world=worlds[current],slug=mini?models[piece]:world[0];
  const title=mini?modelTitle(slug):world[1];
  const count=mini?models.length:worlds.length;
  const n=mini?piece:current;
  const views=mini?["Collection","Close-up","On tile"]:["Scenery","Board","Specials"];
  const music=useScore(world[0]);
  const portal=slug==="backstreet"||slug==="doorway";
  const sync=(i:number)=>(mini?setPiece:setCurrent)((i+count)%count);
  const tab=(showMini:boolean)=>{if(showMini!==mini){setMini(showMini);setView(0);}};
  function showIndex(){setCursor(n);setPicker(true);}
  useEffect(()=>{
    try{
      const mounted=createStage(host.current!,(next,canTint)=>{
        setStatus(next);
        if (next==="ready") setTintable(!!canTint);
      });
      stage.current=mounted;
      return ()=>{mounted.dispose();stage.current=null;};
    }catch{setStatus("failed");}
  },[retry]);
  useEffect(()=>{
    const handleHash=()=>{
      const selection=readPlate(location.hash);
      setMini(selection.mini);
      setView(0);
      if(selection.mini)setPiece(selection.piece);
      else setCurrent(selection.current);
      setPicker(false);
    };
    addEventListener("hashchange",handleHash);
    return ()=>removeEventListener("hashchange",handleHash);
  },[]);
  useEffect(()=>{
    if(location.hash!==plateHash(slug,mini))history.replaceState(null,"",plateHash(slug,mini));
    document.title=title+" · Road to Riches";
    void stage.current?.select({world,piece:mini?slug:null,view,tint});
  },[slug,title,world,mini,view,tint,retry]);
  useEffect(()=>stage.current?.setMotion(motion),[motion,retry]);
  useEffect(()=>{
    if(picker){
      modal.current?.showModal();
      modal.current?.querySelector<HTMLButtonElement>("button.plate[aria-pressed=true]")?.focus();
    }
    else modal.current?.close();
  },[picker]);
  useEffect(()=>{
    if(picker)modal.current?.querySelectorAll<HTMLButtonElement>("button.plate")[cursor]?.focus();
  },[picker,cursor]);
  useEffect(()=>{
    function key(e:KeyboardEvent) {
      if(e.ctrlKey||e.metaKey||e.altKey||e.shiftKey)return;
      const k=e.key.toLowerCase();
      const h=k==="a"||k==="arrowleft"?-1:k==="d"||k==="arrowright"?1:0;
      const v=k==="w"||k==="arrowup"?-1:k==="s"||k==="arrowdown"?1:0;
      if(picker) {
        const columns=getComputedStyle(modal.current!.querySelector(".plates")!).gridTemplateColumns.split(" ").length;
        if(h||v) setCursor((cursor+h+v*columns+count)%count);
        else if((k===" "||k==="enter") && e.target instanceof HTMLButtonElement && e.target.classList.contains("plate")) {sync(cursor);setPicker(false);}
        else return;
      } else if(k==="q"||k==="e") tab(!mini);
      else if(h) sync(n+h);
      else if(v) setView((view+v+3)%3);
      else if(k===" " && !(e.target instanceof HTMLButtonElement))setView((view+1)%3);
      else if(k==="c" && mini && tintable)setTint((tint+2)%5-1);
      else if(k==="i")showIndex();
      else if(k==="m")music.toggle();
      else if(k==="+"||k==="=")stage.current?.magnify(1.2);
      else if(k==="-")stage.current?.magnify(.83);
      else if(k==="0"||k==="escape")stage.current?.reset();
      else return;
      e.preventDefault();
    }
    addEventListener("keydown",key);
    return ()=>removeEventListener("keydown",key);
  });
  return <main className={"atlas"+(mini?" cabinet":"")}>
    <header>
      <div className="atlas-brand"><Compass/><div><small>Road to Riches</small>Royal Atlas</div></div>
      <nav aria-label="Collection" title="Switch collection (Q / E)">
        <button aria-pressed={!mini} onClick={()=>tab(false)}><Mark name="world"/>Worlds</button>
        <button aria-pressed={mini} onClick={()=>tab(true)}><Mark name="box"/>Miniatures</button>
      </nav>
      <button className="atlas-audio" aria-pressed={music.enabled} title="Toggle music (M)"
        aria-label={(music.enabled?"Pause ":"Play ")+music.title} onClick={music.toggle}>
        <i><Mark name={music.enabled?"pause":"play"}/></i>
        <span><small>{music.busy?"Tuning…":music.enabled?"Now playing":"Soundtrack"}</small>{music.title||"Royal Orchestra"}</span>
      </button>
    </header>
    <div className="atlas-stage" ref={host} role="img" aria-label={title+" in 3D"} />
    <div className="atlas-tools">
      <button aria-label="Zoom in" title="Zoom in (+)" onClick={()=>stage.current?.magnify(1.2)}><Mark name="more"/></button>
      <button aria-label="Zoom out" title="Zoom out (−)" onClick={()=>stage.current?.magnify(.83)}><Mark name="less"/></button>
      <button aria-label="Reset camera" title="Reset camera (0)" onClick={()=>stage.current?.reset()}><Mark name="reset"/></button>
      <button aria-label={motion?"Pause motion":"Resume motion"} title={motion?"Pause motion":"Resume motion"} onClick={()=>setMotion(!motion)}><Mark name={motion?"pause":"play"}/></button>
    </div>
    {status!=="ready" && <div className="atlas-status" role="status">{status==="failed"?
      <><span>Unable to display this model.</span> <button onClick={()=>setRetry(retry+1)}>Try again</button></>:<><Compass/>Opening {title}</>}</div>}
    <div className="atlas-view">
      {mini && tintable && <div className="swatches" aria-label="Model colors">{[portal?"#56cfff":"#99a4b0", ...ownerColors].map((c,i)=>
        <button key={c} title={portal&&i===0?"Cyan":swatches[i]} aria-label={portal&&i===0?"Cyan":swatches[i]} style={{backgroundColor:c}}
          aria-pressed={tint===i-1} onClick={()=>setTint(i-1)}/>)}</div>}
      <div className="atlas-modes" title="Change view (W / S)">{views.map((name,i)=><button key={name} onClick={()=>setView(i)}
        aria-pressed={i===view}>{name}</button>)}</div>
    </div>
    <footer>
      <button className="atlas-index" aria-label="Index" onClick={showIndex} title="Open index (I)"><Mark name="index"/><span>Index</span></button>
      <section className="atlas-title">
        <button aria-label="Previous" title="Previous (A)" onClick={()=>sync(n-1)}><Mark name="prev"/></button>
        <div aria-live="polite"><small>{number(n)} / {count}　✦　{mini?family(slug):world[3]}</small>
          <h1>{title}</h1></div>
        <button aria-label="Next" title="Next (D)" onClick={()=>sync(n+1)}><Mark name="next"/></button>
      </section>
      {mini?<a className="atlas-game" aria-label="Download GLB" href={"/atlas/pieces/"+slug+".glb"} download><span>Download GLB</span><Mark name="enter"/></a>:
        <a className="atlas-game" aria-label="Open board" href={"/trodain?realm="+world[0]}><span>Open board</span><Mark name="enter"/></a>}
    </footer>
    <dialog ref={modal} onCancel={()=>setPicker(false)} aria-label="Index">
      <div className="atlas-heading"><Compass/><h2>{mini?"Miniatures":"Worlds"}</h2><button aria-label="Close index" onClick={()=>setPicker(false)}><Mark name="close"/></button></div>
      <div className="plates">{Array.from({length:count},(_,i)=>{
        const code=mini?models[i]:worlds[i][0];
        const name=mini?modelTitle(code):worlds[i][1];
        return <button className="plate" key={code} aria-pressed={cursor===i} onFocus={()=>setCursor(i)}
          onClick={()=>{sync(i);setPicker(false);}}>
          <img src={"/atlas/plates/"+code+(mini?".png":".jpg")} alt=""/><span>{name}</span>
        </button>;
      })}</div>
    </dialog>
  </main>;
}
