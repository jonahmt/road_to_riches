import * as T from "three";
import type { Realm } from "./catalog.ts";

// Motion belongs to named pivots authored in Blender. Static groups stay merged.
export function animateRealm(root: T.Group, realm: Realm) {
  const moves: ((t: number) => void)[] = [];
  root.traverse(node => {
    const id = node.name;
    const p = node.position.clone();
    const r = node.rotation.clone();
    const phase = moves.length * 2.41;
    if (node instanceof T.Mesh && (node.material.transparent ||
      /^Drifter_(Fireflies|Sparks|Dust|Snowfall|Embers|Ash|Cinders|Glints|Bubbles)/.test(id))) {
      node.castShadow=false;
    }
    if (id.startsWith("Rotor_Gear")) {
      const speed=Number(id.slice(-1))%2===0?.36:-.72;
      moves.push(t => node.rotation.z = r.z + speed*t);
    } else if (id === "Drifter_Manta" || id === "Drifter_School") {
      moves.push(t => {
        node.position.x=p.x+.86*Math.sin(.38*t+phase);
        node.position.y=p.y+.22*Math.sin(.84*t+phase);
      });
    } else if (id.startsWith("WaferBoat_")) {
      moves.push(t => {
        node.position.y=p.y+.13*Math.sin(t*1.37+phase);
        node.rotation.z=r.z+.067*Math.sin(t*.91+phase);
        node.rotation.y=r.y+.23*Math.sin(t*.49+phase);
      });
    } else if(id === "MoonBackdrop") {
      moves.push(t => node.rotation.z=r.z+.042*t);
    } else if (id === "WaveFront" || id === "WaveBack") {
      moves.push(t => node.position.x=p.x+(id === "WaveFront" ? 1.1 : -1.1)*Math.sin(.67*t));
    } else if (id.startsWith("FlyingBook_")) {
      moves.push(t => {
        node.position.set(p.x+.8*Math.cos(.58*t+phase),p.y+.38*Math.sin(t+phase),p.z+1.22*Math.sin(.58*t+phase));
        node.rotation.z=r.z+.18*Math.sin(t*1.3+phase);
        node.rotation.x=r.x+.19*Math.cos(t*.8+phase);
      });
    } else if (id.startsWith("Bee_")) {
      moves.push(t => {
        const a=t*.95 + phase;
        node.position.set(p.x+1.45*Math.sin(a),p.y+.31*Math.sin(2.64*a),p.z+.87*Math.cos(a));
        node.rotation.y=r.y+.59*Math.sin(a);
        node.rotation.z=r.z+.083*Math.sin(3*a);
      });
    } else if (id === "GondolaA" || id === "GondolaB") {
      moves.push(t => {
        const distance = Math.sin(t * .23 + .52) * (id === "GondolaA" ? 1 : -1);
        node.position.set(p.x + 17*distance, p.y + 1.7*distance, p.z - 8.5*distance);
      });
    } else if (id === "Pendulum" || id === "Bell") {
      moves.push(t => node.rotation.z = r.z + .13*Math.sin(t * (id === "Bell" ? 1.31 : 2.54)));
    } else if (id === "MillWheel" || id.startsWith("Rotor_") || /^Gear[ABC]$/.test(id)) {
      const speed = id === "MillWheel" ? .38 : id.startsWith("Rotor_") ?
        -.69 - .12*Math.sin(phase) : id === "GearB" ? -.27 : id === "GearC" ? -.36 : .18;
      moves.push(t => node.rotation.z = r.z + speed*t);
    } else if (id === "Locomotive" || id === "Airplane" || id === "Carousel") {
      const speed = id === "Locomotive" ? .18 : id === "Airplane" ? -.22 : .21;
      moves.push(t => node.rotation.y = r.y + t*speed);
    } else if (id === "MinuteHand" || id === "HourHand") {
      moves.push(t => node.rotation.z = r.z - t*.128/(id === "MinuteHand" ? 1 : 12));
    } else if (id.startsWith("Orbiter_") || id === "Petals" || id === "Swallowtails") {
      const speed = id === "Orbiter_Armillary" ? .094 : id === "Petals" ? .13 : id === "Swallowtails" ? .14 : .35;
      moves.push(t => node.rotation.y = r.y + speed*t);
    } else if (id.startsWith("Drifter_") || id === "Cascade") {
      const height = id === "Cascade" ? .042 : id === "Drifter_Hammer" ? .86 : .22;
      moves.push(t => node.position.y = p.y + height*Math.sin(t*(id === "Cascade" ? 3 : .84) + phase));
    } else if (id.startsWith("Bolt_") && node instanceof T.Mesh) {
      // Keep the flash on the fork itself. Never flash the whole viewport.
      const material = node.material.clone();
      node.material = material;
      material.transparent = true;
      material.depthWrite = false;
      node.castShadow = false;
      const index = Number(id.slice(5));
      moves.push(t => {
        const a = (t + index*1.83) % 5.5;
        material.opacity = .23 + .77*Math.exp(-2.2*a) + .13*Math.sin(a*2.3)**4;
      });
    }
  });
  const specs: Partial<Record<Realm, [number, number, number]>> = {
    "ski-resort": [0xfffcff, .13, -1.9], frostfire: [0xfffaff, .124, -1.25],
    "moon-garden": [0xffef93, .14, .31], shrine: [0xffc0ca, .14, -.92],
    coral: [0xc2ffff, .09, .68], honeyvale: [0xffdf7e, .095, .26],
    glasshouse: [0xffefa5, .095, .2], "sun-dunes": [0xffd170, .075, .17],
    starfall: [0xffecb6, .111, .19], "cloud-library": [0xfff5db, .126, .29],
  };
  const spec = specs[realm];
  if (spec) {
    const [color,size,speed] = spec;
    const n = speed < 0 ? 275 : 128;
    const points = new T.BufferGeometry();
    const xyz = new T.BufferAttribute(new Float32Array(n*3), 3).setUsage(T.DynamicDrawUsage);
    points.setAttribute("position", xyz);
    const material = new T.PointsMaterial({color, size, transparent:true, opacity:.8, depthWrite:false});
    material.onBeforeCompile = shader => {
      shader.fragmentShader = shader.fragmentShader.replace("#include <opaque_fragment>",
        "diffuseColor.a*=1.-smoothstep(.22,.5,distance(gl_PointCoord,vec2(.5)));\n#include <opaque_fragment>");
    };
    const cloud = new T.Points(points, material);
    cloud.frustumCulled = false;
    root.add(cloud);
    moves.push(t => {
      for(let i = 0; i<n; i++) {
        const y = T.MathUtils.euclideanModulo(i*1.791 + t*speed, 15);
        xyz.setXYZ(i, (i*21.367 % 56) - 28 + 1.7*Math.sin(t*.71 + i*2),
          y - 3, (i*19.645 % 49) - 27 + Math.cos(t*.64 + i));
      }
      xyz.needsUpdate = true;
    });
  }
  const animate = (t:number) => { for(const move of moves) move(t); };
  animate(0);
  return animate;
}
