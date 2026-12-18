type Point = [number, number];

function polygon(points: Point[]) {
  const path = new Path2D();
  for (const [x, y] of points) path.lineTo(x, y);
  path.closePath();
  return path;
}

function starPoints(): Point[] {
  const outer = 184;
  const inner = outer * Math.sin(Math.PI / 10) / Math.sin(3 * Math.PI / 10);
  return Array.from({ length: 10 }, (_, i) => {
    const angle = -Math.PI / 2 + i * Math.PI / 5;
    const r = i % 2 === 0 ? outer : inner;
    return [256 + r * Math.cos(angle), 218 + r * Math.sin(angle)];
  });
}

function questionMark() {
  const path = new Path2D(
    "M139 128 C140 69 188 35 258 35 C328 35 372 70 372 130 " +
    "C372 204 289 207 289 249 Q289 263 278 263 H226 Q214 263 214 251 " +
    "C214 170 293 180 293 129 C293 108 279 96 256 96 " +
    "C230 96 219 110 215 133 Q213 143 201 142 L151 140 Q138 140 139 128 Z",
  );
  path.moveTo(294, 326);
  path.arc(252, 326, 42, 0, Math.PI * 2);
  return path;
}

// Grain is seeded in tile space so that redrawing a square preserves the wash.
function wash(ctx: CanvasRenderingContext2D) {
  let seed = 137;
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  for (const r of [36, 13, 3]) {
    for (let i = 0; i < 12000 / r; i++) {
      ctx.fillStyle = random() < 0.52 ? "#fffde91a" : "#6922360b";
      ctx.beginPath();
      ctx.ellipse(64 + random() * 384, 25 + random() * 351,
        r * (0.4 + random()), r * 0.41, random() - 0.8, 0, 2 * Math.PI);
      ctx.fill();
    }
  }
}

/** The label is painted separately in the lower portion of a 512px board tile. */
export function paintFlatIcon(ctx: CanvasRenderingContext2D, type: string): void {
  let shape: Path2D;
  let highlight: string;
  let hatching: Point[];
  let points: Point[] = [];

  switch (type) {
    case "BOON":
      points = starPoints();
      shape = polygon(points);
      highlight = "M119 169 L208 162 L250 65 L220 174 Z";
      hatching = [[164, 349], [300, 315]];
      break;
    case "TAKE_A_BREAK":
      shape = new Path2D("M288 40 A164 164 0 1 0 400 295 C236 320 164 133 288 40 Z");
      highlight = "M114 224 Q94 92 256 52 Q120 104 114 224 Z";
      hatching = [[153, 320], [276, 353]];
      break;
    case "VENTURE":
      shape = questionMark();
      highlight = "M154 120 Q170 47 269 48 Q183 60 167 122 Z M224 318 Q231 293 263 298 Q237 304 224 318 Z";
      hatching = [[302, 186], [259, 359]];
      break;
    default:
      return;
  }

  ctx.save();
  const pink = type === "VENTURE";
  const pigment = ctx.createLinearGradient(205, 40, 314, 364);
  pigment.addColorStop(0, pink ? "#ffadd4" : "#fff1a0");
  pigment.addColorStop(0.44, pink ? "#ff5aa3" : "#ffd239");
  pigment.addColorStop(1, pink ? "#f33378" : "#f69213");
  ctx.lineJoin = "round";
  ctx.strokeStyle = "#091125";
  ctx.lineWidth = 15;
  ctx.stroke(shape);
  ctx.fillStyle = pigment;
  ctx.fill(shape);
  ctx.clip(shape);
  for (let i = 0; i < points.length; i++) {
    ctx.fillStyle = i % 2 ? "#fffcba47" : "#cb642014";
    ctx.fill(polygon([[256, 218], points[i], points[(i + 1) % points.length]]));
  }
  wash(ctx);
  ctx.lineWidth = 8;
  ctx.strokeStyle = pink ? "#ffcade" : "#ffe896";
  ctx.stroke(shape);
  ctx.fillStyle = "#fffde4e6";
  ctx.fill(new Path2D(highlight));
  ctx.fillStyle = "#671e3259";
  for (const [x, y] of hatching) {
    for (let i = 0; i < 5; i++) {
      const dx = x + 8 * i, dy = y + i;
      ctx.fill(polygon([[dx, dy], [dx + 4, dy + 1], [dx + 15, dy - 28 + 3 * i]]));
    }
  }
  ctx.restore();
}
