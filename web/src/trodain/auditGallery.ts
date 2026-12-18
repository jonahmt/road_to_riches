import { referenceGeometry } from "./referenceGeometry";

// Development only. Measure the actual app at CSS viewport sizes, using one
// renderer and independent gallery snapshots. A candidate needs visual review.
const referenceSize = [880,495];
const sizes = [referenceSize,[1440,688],[1280,720],[1024,600],[844,390],[390,844]];
const delay = (ms:number) => new Promise(resolve => setTimeout(resolve,ms));

// Inspect actual typeset lines, including offsets within each control. A
// heading's flex box can be centered while its lettering is left-aligned.
function measure(doc:Document) {
  const rows:string[] = [];
  const box = (r:DOMRect) => [r.x,r.y,r.width,r.height].map(Math.round).join(" ");
  const range = doc.createRange();
  const root = doc.querySelector(".trodain")!;
  for(const el of root.querySelectorAll<HTMLElement>("*:not(svg,svg *,canvas,style,script)")) {
    if(!el.checkVisibility({opacityProperty:true,visibilityProperty:true}) || el.closest(".sr-only,.th-route-info")) continue;
    const rect=el.getBoundingClientRect();
    if(rect.width<=1||rect.height<=1) continue;
    const tag=el.classList[0] || el.localName;
    const style=doc.defaultView!.getComputedStyle(el);
    const font=Math.round(parseFloat(style.fontSize));
    if(el.classList.length || el.matches("header,section,table,button,input,dl,article,h2"))
      rows.push(tag+" "+box(rect)+" @"+font);
    for(const child of el.childNodes) {
      if(child.nodeType!==Node.TEXT_NODE || !child.textContent?.trim()) continue;
      range.selectNodeContents(child);
      for(const line of range.getClientRects())
        rows.push("  "+child.textContent.trim().slice(0,36)+" | "+box(line)+" @"+font);
    }
  }
  return rows.join("\n");
}

function findings(doc:Document) {
  const hits = new Set<string>();
  const view = doc.defaultView!;
  const visible = (el:Element) => el.checkVisibility({ opacityProperty:true, visibilityProperty:true });
  const label = (el:Element) => el.getAttribute("aria-label") || el.textContent?.trim().slice(0,26) || el.className;
  const modal = doc.querySelector('dialog[open], [role="dialog"][aria-modal="true"]');
  const root = modal ?? doc.querySelector(".trodain");
  if (!root || doc.querySelector(".court-loader")) return ["Loading or missing game"];
  const buttons = root.querySelectorAll<HTMLElement>("button:enabled, input:enabled, select:enabled");
  for (const el of buttons) {
    if (!visible(el) || el.closest("[hidden],[inert]")) continue;
    const r = el.getBoundingClientRect(), x = r.left+r.width/2, y = r.top+r.height/2;
    if (!r.width || !r.height) continue;
    const top = doc.elementFromPoint(x,y);
    if (!top) hits.add("Offscreen · "+label(el));
    else if (!el.contains(top) && view.getComputedStyle(el).pointerEvents !== "none")
      hits.add(label(el)+" covered by "+(top.closest("button")?.getAttribute("aria-label") || top.classList[0] || top.tagName));
  }
  // Compare real glyph runs, excluding hidden labels and intentionally clipped
  // screen-reader helpers. Containers alone have large transparent regions.
  const walker = doc.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  const range = doc.createRange();
  const runs: {rect:DOMRect, text:string, el:Element}[] = [];
  while (walker.nextNode()) {
    const node=walker.currentNode, el=node.parentElement!, text=node.textContent?.trim().slice(0,22);
    if (!text || !visible(el) || el.closest("svg,style,script,[hidden],.sr-only,.th-route-info") || el.getBoundingClientRect().width<=1) continue;
    range.selectNodeContents(node);
    for (const rect of range.getClientRects()) {
      if (rect.width<3 || rect.height<5) continue;
      if (rect.right>view.innerWidth+2 || rect.left< -2 || rect.top< -2 || rect.bottom>view.innerHeight+2)
        hits.add("Outside · "+text);
      for (const prev of runs) {
        const other=prev.rect;
        if (el===prev.el || Math.min(rect.bottom,other.bottom)-Math.max(rect.top,other.top)<Math.min(rect.height,other.height)*.38) continue;
        if (Math.min(rect.right,other.right)-Math.max(rect.left,other.left)>4)
          hits.add(prev.text+" overlaps "+text);
      }
      runs.push({rect,text,el});
    }
  }
  return [...hits];
}

export async function auditGallery(ids:string[]) {
  const params=new URLSearchParams(location.search);
  const viewports=params.has("measure")?[referenceSize]:sizes;
  const selected=params.getAll("screen");
  const screens=selected.length?ids.filter(id=>selected.includes(id)):ids;
  if(!screens.length) throw new Error("Unknown gallery screen");
  const root=document.getElementById("root")!;
  root.innerHTML=`<style>
    body{font:15px/1.4 system-ui}header{display:flex;align-items:center;gap:14px;padding:12px;background:#0c182a}
    button{font:inherit;cursor:pointer;color:#ffdda3;background:#192e49;border:1px solid #c6a568;border-radius:6px;padding:5px 12px}
    section{position:relative;overflow:hidden;background:#080f19;height:55vh}iframe{border:0;transform-origin:0 0;position:absolute}
    article{display:grid;grid-template-columns:260px 1fr;gap:15px;margin:8px 14px;align-items:center}
    p,details{margin:10px 14px}output{font-variant-numeric:tabular-nums}
    summary{cursor:pointer}pre{white-space:pre-wrap}
    </style><header><strong>Courtyard layout review</strong><button>Run checks</button><output></output></header>
    <section><iframe title="Screen under test"></iframe></section>
    <p>Check each flagged screen visually. Scrollable content and hidden transitions can also trigger a flag.
    Expand a reference measurement to see x, y, width, height and @font in CSS pixels.</p><div></div>`;
  const frame=root.querySelector("iframe")!, results=root.querySelector("div")!;
  const run=root.querySelector("button")!, progress=root.querySelector("output")!;
  function fit() {
    const scale=Math.min(innerWidth/+frame.width,frame.parentElement!.clientHeight/+frame.height,1);
    frame.style.transform="scale("+scale+")";
    frame.style.left=(innerWidth-scale*+frame.width)/2+"px";
  }
  window.addEventListener("resize",fit);
  function show(id:string,w:number,h:number) {
    frame.width=String(w);
    frame.height=String(h);
    fit();
    // A hash-only navigation to the same example would preserve its
    // final menu step on a targeted rerun. Reload only in that case.
    if (frame.contentWindow?.location.hash === "#"+id) frame.contentWindow.location.reload();
    else frame.src="/trodain-review.html?preview#"+id;
  }
  // Check later steps too. Only click local gallery controls that cannot
  // submit an order, acknowledge a receipt or connect to a live game.
  const paths:Record<string,(string|number)[]> = {
    PRE_ROLL:[".th-manage"],
    first_roll:[".th-roll"],
    cpu_turn:[360],
    board_overview:[".th-map"],
    BUY_STOCK:[".th-stock-ask .th-gold",".cx-confirm"],
    SELL_STOCK:[".cx-confirm",".cx-entry > button"],
    LIQUIDATION:[".liquidation-asset-options button:first-child",".cx-confirm"],
    INVEST:[".th-choice .th-gold",".iv-actions button:last-child"],
    liquidation_property:[".liquidation-asset-options button:last-child"],
    CHOOSE_SHOP_BUY:[".investment-selected-shop button"],
    CHOOSE_SHOP_SELL:[".investment-selected-shop button",".trade-player-options button:first-child"],
    TRADE:[".trade-player-options button:first-child",".trade-focused-property button",
      ".trade-navigation-actions button[data-menu-first]",".trade-focused-property button",
      ".trade-navigation-actions button[data-menu-first]",".trade-gold-terms button:last-child"],
    promotion_completed:[".ce-continue"],
    "shop_purchase-district":[".court-growth button"],
    shop_investment:[2000],
    "arcade_result-pair":[2150],
    "arcade_result-triple":[2150],
    "arcade_result-miss":[2150],
  };
  paths.investment_credit=paths.INVEST;
  paths.stock_unaffordable=paths.BUY_STOCK.slice(0,1);
  const total=viewports.length*screens.reduce((sum,id)=>sum+1+(paths[id]?.length??0),0);
  show(screens[0],viewports[0][0],viewports[0][1]);
  async function advance(selector:string|number) {
    if(typeof selector==="number") return delay(selector);
    const button=frame.contentDocument!.querySelector<HTMLButtonElement>(selector);
    if (!button || button.disabled) throw new Error("Missing action "+selector);
    button.click();
    await delay(selector===".court-growth button"?1500:350);
  }
  async function settle(id:string) {
    // Sample the short handoff before the CPU windup. For all other
    // views, allow the entrance and staggered result rows to finish.
    await delay(id==="cpu_turn"?120:id==="event_die"||id==="movement_die"?1150:610);
    for(let n=0;n<30;n++) {
      const doc=frame.contentDocument!;
      if(doc.location.hash==="#"+id && doc.querySelector(".trodain")&&!doc.querySelector(".court-loader")) break;
      await delay(150);
    }
    const doc=frame.contentDocument!;
    if(doc.location.hash!=="#"+id) throw new Error("Gallery did not reach "+id);
    if (["PRE_ROLL","first_roll","board_overview"].includes(id)) {
      for(let n=0;n<20 && !doc.querySelector(".th-menu");n++) await delay(50);
    }
    const entrances=doc.getAnimations().filter(animation=>{
      const effect=animation.effect;
      return effect instanceof doc.defaultView!.KeyframeEffect &&
        effect.target?.matches(".th-menu,.th-slot,.tr-results tbody tr,.court-shop") &&
        effect.getTiming().iterations===1;
    });
    if(entrances.length) await Promise.race([delay(800),Promise.allSettled(entrances.map(a=>a.finished))]);
    return doc;
  }
  run.onclick=async()=>{
    run.disabled=true;
    results.replaceChildren();
    let done=0, flagged=0;
    try {
      for(const [w,h] of viewports) for(const id of screens) {
        progress.textContent=`${done} / ${total} · ${w}×${h} · ${id}`;
        show(id,w,h);
        const doc=await settle(id);
        const steps=paths[id]??[];
        for(let step=0;step<=steps.length;step++) {
          let warnings:string[];
          try {
            if(step) await advance(steps[step-1]);
            warnings=findings(doc);
            if (w===referenceSize[0]&&h===referenceSize[1]) warnings.push(...referenceGeometry(doc,id,step));
          } catch(error) { warnings=[String(error)]; }
          if(w===referenceSize[0]&&h===referenceSize[1]&&doc.querySelector(".trodain")) {
            const block=document.createElement("details"),title=document.createElement("summary"),metrics=document.createElement("pre");
            title.textContent=id+" · "+(step+1);
            metrics.textContent=measure(doc);
            block.append(title,metrics);
            results.append(block);
          }
          if(warnings.length) {
            flagged++;
            const row=document.createElement("article"), inspect=document.createElement("button");
            inspect.textContent=w+"×"+h+" · "+id+(step?" step "+(step+1):"");
            inspect.onclick=async()=>{
              if(run.disabled)return;
              show(id,w,h);
              window.scrollTo(0,0);
              await settle(id);
              for(const selector of steps.slice(0,step)) await advance(selector);
            };
            row.append(inspect,document.createTextNode(warnings.join(" / ")));
            results.append(row);
          }
          done++;
        }
      }
      progress.textContent=done+" checked · "+flagged+" flagged";
    } catch(error) { progress.textContent=String(error); }
    finally {run.disabled=false}
  };
}
