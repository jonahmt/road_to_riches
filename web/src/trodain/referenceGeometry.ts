// Desktop checkpoints from design/trodain_parity.md and its linked frame
// comparisons. Coordinates are in the 880 x 495 game image, excluding chrome.
// A range measures the actual line, which can drift within a stationary panel.
export function referenceGeometry(doc:Document, screen:string, step:number) {
  const issues:string[] = [];
  const style=(el:Element)=>doc.defaultView!.getComputedStyle(el);
  const compare=(label:string, actual:number[], target:number[], tolerance:number)=>{
    if (actual.some((n,i)=>Math.abs(n-target[i])>tolerance))
      issues.push(label+" measured "+actual.map(Math.round).join(", ")+" expected "+target.join(", "));
  };
  function panel(selector:string,x:number,y:number,w:number,h:number) {
    const el=doc.querySelector(selector);
    if (!el) return issues.push("Missing "+selector);
    const r=el.getBoundingClientRect();
    compare(selector,[r.x,r.y,r.width,r.height],[x,y,w,h],5);
  }
  function line(selector:string,edge:"left"|"right",x:number,y:number,font:number) {
    const el=doc.querySelector(selector);
    if (!el) return issues.push("Missing "+selector);
    const range=doc.createRange();
    range.selectNodeContents(el);
    const r=range.getBoundingClientRect();
    compare(selector+" "+edge+" and center",[r[edge],r.y+r.height/2],[x,y],5);
    compare(selector+" type",[parseFloat(style(el).fontSize)],[font],1.5);
  }
  if(screen==="PRE_ROLL"||screen==="first_roll"&&!step) {
    panel(".th-menu",55,28,245,140);
    panel(".th-roster",564,266,261,168);
    if (step) panel(".th-shop-back",251,435,187,20);
  }
  if (screen==="cpu_turn"&&!step) panel(".th-status",150,40,581,72);
  if (["BUY_SHOP","FORCED_BUYOUT","CONFIRM_STOP","stop_at_bank","stop_at_shop","investment_empty"].includes(screen) ||
      ["INVEST","BUY_STOCK"].includes(screen)&&!step) {
    panel(".iv-question",55,28,318,45);
    line(".iv-question","left",70,50,20);
    panel(".th-choice",55,78,245,(screen==="stop_at_bank"||screen==="investment_empty")?45:80);
  }
  if (screen==="INVEST"&&step===1||screen==="BUY_SHOP"||screen==="FORCED_BUYOUT"||screen==="stop_at_shop") {
    panel(".court-shop",600,83,225,177);
    if (screen!=="stop_at_shop") panel(".iv-shares",592,18,236,68);
    line(".court-shop header span","right",808,121,16);
    line(".court-shop dt","right",808,144,16);
    line(".court-shop dd","right",815,164,19);
    line(".court-shop dd:nth-of-type(2)","right",815,206,19);
  }
  if (screen==="INVEST"&&step===2) {
    panel(".iv-counter",389,101,102,54);
    panel(".iv-quote",280,156,360,225);
    line(".iv-quote dt","right",490,217,16);
  }
  if (screen==="SELL_STOCK"||step>0&&["BUY_STOCK","LIQUIDATION"].includes(screen)) {
    panel(".cx-table",390,120,340,200);
    panel(".cx-purse",567,40,258,50);
    line(".cx-purse dt","left",621,54,16);
    line(".cx-row b","right",539,171,19);
    if (step>=(screen==="SELL_STOCK"?1:2)) {
      panel(".cx-order dl",55,155,270,162);
      line(".cx-order dt","left",74,176,16);
      line(".cx-values span:last-child","right",312,198,19);
    }
  }
  if (["TRADE","ACCEPT_OFFER","COUNTER_PRICE"].includes(screen)&&(screen!=="TRADE"||step>=5))
    panel(".cc-pair",147,94,586,149);
  if (screen==="CANNON_TARGET") panel(".action-list button",227,176,142,81);
  if (["VACANT_PLOT_TYPE","RENOVATE"].includes(screen)) line(".action-list button","left",161,179,16);
  if (screen==="CHOOSE_VENTURE_CELL") panel(".th-venture",262,97,356,356);
  if (screen==="venture_card_revealed") panel(".tv-description",144,308,592,135);
  if (screen==="promotion_completed"&&step) panel(".ce-salary",223,121,433,144);
  if (screen.startsWith("stock_price_changed")) {
    panel(".ce-quote",193,32,490,98);
    panel(".ce-holdings",197,151,486,95);
  }
  if (screen.startsWith("stock_trade")) panel(".ce-dialog",144,209,592,78);
  if (screen==="notice") panel(".court-notice",144,209,592,78);
  if (screen==="shop_purchase-district"&&!step) panel(".court-growth",144,209,592,78);
  if (screen.startsWith("rent_payment")) panel(".ce-rent-receipt",176,30,520,101);
  if (screen==="rent_payment-payouts") panel(".ce-dividends",176,137,520,128);
  if (screen==="arcade_intro") panel(".ta-reels",290,155,164,162);
  if (screen.startsWith("arcade_result")&&step) panel(".ta-display",145,365,590,87);
  if (["victory","defeat","no_winner"].includes(screen)) {
    panel(".tr-target",300,85,400,50);
    panel("table",147,150,585,239);
    line("tbody th","right",310,217,16);
    line("tbody tr:last-child th","right",310,371,16);
  }
  if(screen.startsWith("final_") && doc.querySelectorAll(".offer-response-actions button").length!==2)
    issues.push("Expected final Accept and Reject choices");
  if(screen==="investment_credit" && step===2 && !doc.querySelector(".iv-actions output"))
    issues.push("Missing investment shortfall");
  if(screen==="stock_unaffordable" && step===1 && !doc.querySelector(".cx-locator figcaption"))
    issues.push("Missing unaffordable district caption");
  return issues;
}
