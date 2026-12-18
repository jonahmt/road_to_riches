import { isProperty, portalColor, specialLabel, squareModel, type Realm } from "../atlas/catalog.ts";
import { gameClock } from "./gameClock";
import * as T from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DISTRICT_BORDER_COLORS, SUIT_COLORS } from "../boardColors";
import type { SquareInfo } from "../protocol";
import { adjustedRent, closedShopTurns, rankOf } from "../shopStatusPresentation";
import { paintFlatIcon } from "./icons";
import s1 from "../../../artifacts/star_shops/glb/level-1.glb?url";
import s2 from "../../../artifacts/star_shops/glb/level-2.glb?url";
import s3 from "../../../artifacts/star_shops/glb/level-3.glb?url";
import s4 from "../../../artifacts/star_shops/glb/level-4.glb?url";
import s5 from "../../../artifacts/star_shops/glb/level-5.glb?url";
import s6 from "../../../artifacts/star_shops/glb/level-6-short.glb?url";
import s7 from "../../../artifacts/star_shops/glb/level-7a-short.glb?url";
import bank from "../../../artifacts/star_shops/landmarks/glb/bank.glb?url";
import spade from "../../../artifacts/star_shops/landmarks/glb/spade.glb?url";
import heart from "../../../artifacts/star_shops/landmarks/glb/heart.glb?url";
import club from "../../../artifacts/star_shops/landmarks/glb/club.glb?url";
import diamond from "../../../artifacts/star_shops/landmarks/glb/diamond.glb?url";

export const ownerColors = ["#377bdc","#de4044","#f9b625","#26aa67"];
export const characters = ["dragon","king","princess","knight"] as const;
const tint = ["#acc4e2","#e1a19c","#f2d782","#93cbb0"];
const urls = {
  s1,s2,s3,s4,s5,s6,s7,bank,spade,heart,club,diamond,
  castle:"/trodain/castle.glb", courtyard:"/trodain/courtyard.glb",
  arcade:"/trodain/arcade.glb",
  ...Object.fromEntries(characters.map(name=>[name,`/trodain/${name}.glb`]))
};
const sizes = [.82,.76,.694,.683,.682,.645,.715];
export { rankOf };

// Grain stays locked to the model when a token spins or the camera pans.
export function inkWash(material:T.MeshStandardMaterial) {
  // Blender's vertex-color emission exports as flat white. Restore the
  // painted starlight before lighting, including after the wash.
  const lit = material.name==="Starlight";
  if(lit) material.emissive.set(0);
  material.customProgramCacheKey=()=>lit?"starlight":"ink";
  material.roughness=.97;
  material.metalness=0;
  material.onBeforeCompile=(shader)=>{
    shader.vertexShader="varying vec3 paper;\n"+shader.vertexShader.replace("#include <begin_vertex>","#include <begin_vertex>\n paper=position;");
    shader.fragmentShader=`
      varying vec3 paper;
      float speck(vec2 p) {
        vec3 v=fract(p.xyx*vec3(.1031,.1030,.0973));
        v+=dot(v,v.yzx+33.33); return fract((v.x+v.y)*v.z);
      }
      float wash(vec2 p) {
        vec2 u=fract(p); u=u*u*(3.-2.*u); vec2 q=floor(p);
        return mix(mix(speck(q),speck(q+vec2(1,0)),u.x),mix(speck(q+vec2(0,1)),speck(q+1.),u.x),u.y);
      }
    `+shader.fragmentShader.replace("#include <color_fragment>",`
      #include <color_fragment>
      vec2 uvp=paper.xy+paper.z*vec2(.63,.89);
      diffuseColor.rgb*=.82+.20*wash(uvp*2.1)+.11*wash(uvp*11.)+.055*wash(uvp*47.);
    `);
    if(lit)shader.fragmentShader=shader.fragmentShader.replace("#include <emissivemap_fragment>", "totalEmissiveRadiance=diffuseColor.rgb*1.35;");
  };
}

export async function loadModels(background?:Realm | false) {
  const loader=new GLTFLoader();
  const result=new Map<string,T.Group>();
  // The five landmark exports embed the same Parchment PNG and sampler.
  // Share one GPU texture within this court, so teardown still owns its maps.
  let parchment:T.Texture|undefined;
  const { castle,courtyard,...figures }=urls;
  const registry=background===false ? figures : background ?
    {...figures,realm:"/atlas/realms/"+background+".glb"} : {...figures,castle,courtyard};
  await Promise.all(Object.entries(registry).map(async ([name,url])=>{
    const {scene}=await loader.loadAsync(url);
    const landmark=["bank","spade","heart","club","diamond"].includes(name);
    scene.traverse(o=>{
      if(!(o instanceof T.Mesh)) return;
      const map=o.material.map;
      if(landmark && map?.name==="Parchment"){
        parchment??=map;
        if(map!==parchment){
          o.material.map=parchment;
          map.dispose();
        }
      }
      o.castShadow=true;
      o.receiveShadow=true;
      inkWash(o.material);
    });
    result.set(name,scene);
  }));
  return result;
}

export type Assets=Awaited<ReturnType<typeof loadModels>>;

// New boards may arrive after the courtyard has already mounted. Resolve only
// the missing models and let the caller decide whether the court is still live.
export async function loadPiece(slug:string,signal?:AbortSignal) {
  const response=await fetch("/atlas/pieces/"+slug+".glb",{signal});
  if(!response.ok)throw new Error("Could not load "+slug);
  const {scene}=await new GLTFLoader().parseAsync(await response.arrayBuffer(),"");
  scene.traverse(o=>{
    if(o instanceof T.Mesh){
      const glass=o.material.name==="Glass";
      o.castShadow=!glass;
      o.receiveShadow=!glass;
      if(!glass)inkWash(o.material);
    }
  });
  return scene;
}

export function instantiate(assets:Assets,name:string,color?:string,portal?:string) {
  const root=assets.get(name)!.clone();
  if(color || portal) root.traverse(o=>{
    if(!(o instanceof T.Mesh))return;
    const hue=o.material.name==="Owner"?color:o.material.name==="Portal"?portal:undefined;
    if(hue){
      o.material=o.material.clone();
      o.material.color.set(hue);
      inkWash(o.material);
      o.material.userData.perPiece=true;
    }
  });
  return root;
}

export function clearPiece(piece:T.Object3D) {
  piece.traverse(o=>{
    if(o instanceof T.Mesh && o.material.userData.perPiece) o.material.dispose();
  });
  piece.removeFromParent();
}

// Temporary effects change the till, but never the architecture.
export { adjustedRent };

function paintTile(canvas:HTMLCanvasElement,sq:SquareInfo,display:string|number) {
  const shop=sq.type==="SHOP", owner=sq.property_owner;
  const c=canvas.getContext('2d')!;
  c.fillStyle="#142036";
  c.fillRect(0,0,512,512);
  if(isProperty(sq.type)){
    c.fillStyle=owner===null?"#c7c9cd":tint[owner];
    c.fillRect(0,0,512,359);
  } else {
    paintFlatIcon(c,sq.type);
  }
  const label=typeof display==="number"?display.toLocaleString("en-US"):display.replaceAll("_"," ");
  c.fillStyle=SUIT_COLORS[label]??"#fff9e9";
  c.font=shop?"1000 125px Arial Black, sans-serif":"1000 76px Arial Black, sans-serif";
  c.textAlign="center";c.textBaseline=shop?"alphabetic":"middle";
  c.strokeStyle=c.fillStyle;c.lineWidth=shop?4:2;
  // Reserve room for the comma below the digits, independent of the font's line height.
  const y=shop?474:455;
  c.strokeText(label,256,y,469);
  c.fillText(label,256,y,469);
}

// World units. The castle and paving sit at zero. Nothing in the scenery
// needs to line up with the route or move as property ownership changes.
export const BOARD_HEIGHT = 12.8;
export const BOARD_OFFSET_Z = 2.5;

// The bank keeps its front steps clear for a row of up to four visitors.
// Slot order is stable as the turn passes from one player to another.
export function bankSlot(index:number,count:number) {
  const size=Math.min(.67,2.36/count);
  return {x:(index-(count-1)/2)*1.39*size,z:bankRow(size),size};
}
export const bankRow=(size:number)=>.35+.68*size;
export const BANK_MAP_SIZE=.50;

export function makeTile() {
  const group=new T.Group();
  const border=new T.MeshStandardMaterial({vertexColors:true,roughness:.88});
  // A broad enamel lip with rounded outside corners and a nearly square inset.
  // Half-width, height, corner radius, linear shading multiplier.
  const profile = [
    [1.956, -.420, .331, .21],
    [1.993, -.378, .368, .31],
    [1.993,  .084, .368, .38],
    [1.976,  .132, .351, .87],
    [1.941,  .160, .316, 1.18],
    [1.725,  .160, .100, 1.09],
    [1.681,  .145, .056, .81],
    [1.663, .1085, .038, .44],
  ];
  const coords: number[] = [], shades: number[] = [], index: number[] = [];
  const segments = 4;
  const ringSize = 4 * (segments + 1);
  for (const [w, y, radius, shade] of profile) {
    const start = coords.length / 3;
    const inset = w - radius;
    for (let corner = 0; corner < 4; corner++) {
      const x = corner < 2 ? inset : -inset;
      const z = corner === 0 || corner === 3 ? inset : -inset;
      for (let j = 0; j <= segments; j++) {
        const angle = (1 - corner - j / segments) * Math.PI / 2;
        coords.push(x + radius * Math.cos(angle), y, z + radius * Math.sin(angle));
        shades.push(shade, shade, shade);
      }
    }
    if (start === 0) continue;
    for (let i = 0; i < ringSize; i++) {
      const a = start + i, b = start + (i + 1) % ringSize;
      index.push(a - ringSize, b - ringSize, b, b, a, a - ringSize);
    }
  }
  for (let i = 1; i < ringSize - 1; i++) index.push(0, i + 1, i);
  const rim=new T.BufferGeometry();
  rim.setAttribute("position",new T.Float32BufferAttribute(coords,3));
  rim.setAttribute("color",new T.Float32BufferAttribute(shades,3));
  rim.setIndex(index);
  const edges=rim.toNonIndexed();
  rim.dispose();
  edges.computeVertexNormals();
  const base=new T.Mesh(edges,border);
  base.castShadow=true;
  const surface=new T.Mesh(new T.PlaneGeometry(3.33,3.33),new T.MeshStandardMaterial({roughness:1}));
  surface.position.y=.1085;
  surface.rotation.x=-Math.PI/2;
  surface.receiveShadow=true;
  surface.castShadow=true;
  group.add(base,surface);
  return {
    group,border,surface,piece:null as T.Group|null,birth:0,edge:"",spin:false,
    model:"",portal:undefined as string|undefined,owner:null as number|null,display:null as string|number|null,
  };
}
export type Tile=ReturnType<typeof makeTile>;

// Only a changed shadow caster needs a shadow pass. Labels can change independently.
export function updateTile(tile:Tile,assets:Assets,sq:SquareInfo,rent:number,animate:boolean,displayRent?:number):boolean {
  const shop=sq.type==="SHOP",owner=sq.property_owner,rank=rankOf(rent);
  const special=squareModel(sq),portal=portalColor(sq);
  const name=shop?"s"+rank:special??(sq.suit??sq.type).toLowerCase();
  const display=!shop ? specialLabel(sq) : closedShopTurns(sq.statuses)!==null ? "CLOSED" :
    owner===null ? sq.shop_current_value??0 : displayRent??adjustedRent(sq,rent);
  const edge=isProperty(sq.type)?DISTRICT_BORDER_COLORS[sq.property_district??0]:"#fff2d2";
  if(tile.edge!==edge){
    tile.edge=edge;
    tile.border.color.set(edge);
  }
  const x=sq.position[0]-16,z=sq.position[1]-16+BOARD_OFFSET_Z;
  const moved=!tile.model || tile.group.position.x!==x || tile.group.position.z!==z;
  if(moved) tile.group.position.set(x,BOARD_HEIGHT,z);
  if(tile.display!==display || tile.owner!==owner || tile.model!==name){
    const material=tile.surface.material;
    let map=material.map instanceof T.CanvasTexture ? material.map : null;
    if(!map){
      const canvas=document.createElement("canvas");
      canvas.width=canvas.height=512;
      map=new T.CanvasTexture(canvas);
      map.colorSpace=T.SRGBColorSpace;
      map.anisotropy=8;
      material.map=map;
      material.needsUpdate=true;
    }
    paintTile(map.image,sq,display);
    map.needsUpdate=true;
    tile.display=display;
  }
  if(tile.model===name && tile.owner===owner && tile.portal===portal && (tile.piece || !assets.has(name))) return moved;
  tile.portal=portal;
  const replaced=tile.piece!==null;
  tile.birth=animate&&replaced?gameClock.now():0;
  tile.owner=owner;
  tile.model=name;
  if(tile.piece) clearPiece(tile.piece);
  tile.spin=sq.type==="SUIT";
  if(!assets.has(name)){tile.piece=null;return moved||replaced;}
  const piece=instantiate(assets,name,owner===null?(shop?"#999b9e":undefined):ownerColors[owner],portal);
  if(shop)piece.scale.setScalar(sizes[rank-1]);
  if(name==="bank")piece.scale.setScalar(.74);
  const b=new T.Box3().setFromObject(piece);
  piece.position.set(-(b.min.x+b.max.x)/2,.109-b.min.y,-(b.min.z+b.max.z)/2);
  const pivot=new T.Group();
  pivot.position.z=shop?-.556:name==="bank"?-.60:special?-.49:-.385;
  pivot.add(piece);
  tile.piece=pivot;
  tile.group.add(pivot);
  return true;
}
