// Camera measurements expressed in this board's four-unit tile pitch.
// The projection is vertical, so a landscape screen expands the side view.
export const SHOTS = {
  follow:  { elevation:58, distance:32.8, lift:-.16, retention:.85 },
  growth: { elevation:58, distance:32.8, lift:0, retention:.69 },
  market: { elevation:64, distance:36.8, lift:2, retention:.66 },
  exchange: { elevation:75, distance:60, lift:0, retention:.73 },
  cursor:  { elevation:55, distance:48,   lift:2.4, retention:.85 },
  survey:  { elevation:75, distance:40,   lift:-.4, retention:.85 },
  dice:    { elevation:36, distance:26.8, lift:4.2, retention:.97 },
  purchase:{ elevation:40, distance:29.6, lift:1.2, retention:.96 },
  victory: { elevation:25, distance:26,   lift:3.76,retention:.96 },
} as const;

export type Shot = keyof typeof SHOTS;
export const GAME_FOV=35;
export const frameMs=(frames:number)=>frames*1000/60;
export const STEP_MS=frameMs(8);
export const WINDUP_MS=frameMs(16);
export const ROUTE_MS=frameMs(52);

export function blend(retention:number,elapsedMs:number) {
  return 1-Math.pow(retention,.03*elapsedMs);
}

export function heightAt(distance:number,fov:number) {
  return 2*distance*Math.tan(fov*Math.PI/360);
}

// Leave the district centered below the price and the row of portraits.
export function districtFrame(shops: readonly {position: readonly number[]}[]) {
  if(!shops.length)return null;
  const xs=shops.map(s=>s.position[0]), zs=shops.map(s=>s.position[1]);
  const left=Math.min(...xs),right=Math.max(...xs),back=Math.min(...zs),front=Math.max(...zs);
  return {
    x:(left+right)/2-16, z:(back+front)/2-16,
    span:(aspect:number)=>Math.max(heightAt(SHOTS.market.distance,GAME_FOV),
      (right-left+4)*1.28/aspect,(front-back+4)*1.4),
  };
}

export const OPENING_ANGLE=48*Math.PI/180;

// All points are relative to the floating board center. Project the front lip,
// the palace above the back row and the broadest bend of the route. The near
// and far edges have different magnifications with the live 35° lens.
export function openingFrame(w:number,h:number) {
  const compact=w/h<=1.3||w<780;
  const top=compact?Math.min(.34*h,174):.035*h;
  const bottom=compact?Math.min(.26*h,90):.04*h;
  const rail=compact?.025*w:h<=685||w<=1020?178:Math.min(254,w*.152)+.033*w;
  const s=Math.sin(OPENING_ANGLE),c=Math.cos(OPENING_ANGLE);
  const focal=h/heightAt(1,GAME_FOV);
  const nearUp=-.42*c-18*s,nearDepth=-.42*s+18*c;
  const farUp=10*c+27*s,farDepth=10*s-27*c;
  const above=(h/2-top)/focal,below=(h/2-bottom)/focal;
  const radius=Math.max(
    (farUp-nearUp+above*farDepth+below*nearDepth)/(above+below),
    18*focal/(w/2-rail)+6*s+10*c,
  );
  const lift=(farUp-above*(radius-farDepth)+nearUp+below*(radius-nearDepth))/2;
  return {span:heightAt(radius,GAME_FOV),y:lift*c,z:-lift*s};
}

// Sample every display callback. A fixed 15 ms threshold would discard every
// other callback on a 75 Hz panel, or two callbacks out of three at 144 Hz.
export function frameDelta(now: number, previous: number) {
  return Math.max(0, Math.min(60, now - previous));
}

export function shopSlide(elapsed: number) {
  return 1 - Math.pow(.82, elapsed * .06);
}
