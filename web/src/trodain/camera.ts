// Camera measurements expressed in this board's four-unit tile pitch.
// The projection is vertical, so a landscape screen expands the side view.
export const SHOTS = {
  follow:  { elevation:58, distance:32.8, lift:-.16, retention:.85 },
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
