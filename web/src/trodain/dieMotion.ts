import { Euler, Quaternion, Vector3 } from "three";

export interface DiePose {
  orientation: Quaternion;
  // Distance above the landing plane as a fraction of the levitation height.
  lift: number;
  lateral: number;
  speed: number;
}

const pitch = new Vector3(.86, -.6, .36).normalize();
const start = new Quaternion().setFromEuler(new Euler(-.33, -.41, .16));
const quarter = Math.PI / 2;
const faces = [[0,0], [0,0], [-1,0], [0,-1], [0,1], [1,0], [0,2]];
const clamp = (x: number) => Math.min(1, Math.max(0, x));

export function settledRotation(value: number) {
  const [x,y] = faces[value] ?? faces[1];
  return new Quaternion().setFromEuler(new Euler(x * quarter, y * quarter, 0));
}

// Integrating angular speed keeps the initial spin gentle and caps the speed
// even if the player pauses for several minutes before throwing.
export function hoverPose(seconds: number): DiePose {
  const t = clamp(seconds / .95);
  const speed = 3 + 13 * t;
  const angle = 3 * seconds + 13 * (.475*t*t + Math.max(0, seconds - .95));
  const rise = 1 - (1 - clamp(seconds / .3)) ** 3;
  return {
    orientation: new Quaternion().setFromAxisAngle(pitch, angle).multiply(start),
    lift: .22 + .78 * rise + .042 * Math.sin(5 * seconds),
    lateral: .9 * Math.sin(3 * seconds), speed,
  };
}

// The value is never sampled locally. It only determines the final rotation.
// Flight uses constant gravity, with the three hops losing energy on impact.
export function throwPose(release: DiePose, progress: number, value: number, serial: number): DiePose {
  const t = clamp(progress);
  const sign = serial % 2 ? 1 : -1;
  const drift = sign * (6 + 2.4 * Math.sin(serial * 7 + release.speed));
  const lift = Math.max(.22, release.lift);
  const arc = (begin: number, end: number) => lift * (t - begin) * (end - t) / (.42 * .42);
  const first = clamp(t / .42);
  const second = clamp((t - .42) / .31);
  const last = clamp((t - .73) / .27);
  const height = t <= .42 ? lift * (1 - first*first)
    : t <= .73 ? arc(.42,.73) : t <= .90 ? arc(.73,.90) : arc(.90,1);
  const lateral = release.lateral * (1 - first) + drift * (first - .76 * second - .24 * last);
  const turn = (3.8 + release.speed * .18) * first;
  const rotation = new Quaternion().setFromAxisAngle(pitch, turn).multiply(release.orientation);
  if (second > 0) {
    const kick = new Vector3(-.3, sign * .55, .8).normalize();
    rotation.premultiply(new Quaternion().setFromAxisAngle(kick, second * 2.5));
  }
  if (last > 0) {
    rotation.slerp(settledRotation(value), 1 - (1-last)**2);
    // The final edge contact rocks past level before resting flat.
    const rock = Math.sin(last * Math.PI * 3) * .24 * (1-last);
    rotation.premultiply(new Quaternion().setFromAxisAngle(pitch, rock));
  }
  return { orientation: rotation, lateral, lift: height, speed: 0 };
}

export function bindReleaseKey(release: () => void, target: Window = window) {
  function handle(event: KeyboardEvent) {
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.isComposing) return;
    if (target.document.body.dataset.gameplayHotkeysSuppressed === "true") return;
    if (event.key !== " " && event.key !== "Enter") return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (!event.repeat) release();
  }
  target.addEventListener("keydown", handle, { capture: true });
  return () => target.removeEventListener("keydown", handle, { capture: true });
}
