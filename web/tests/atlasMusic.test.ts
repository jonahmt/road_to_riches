import assert from "node:assert/strict";
import { closeSync, fstatSync, openSync, readdirSync, readFileSync, readSync } from "node:fs";
import { test, type TestContext } from "node:test";
import { setImmediate } from "node:timers/promises";
import { worlds, type Realm } from "../src/atlas/catalog.ts";
import { theme, type Score } from "../src/atlas/scores.ts";
import { GalleryPlayer } from "../src/atlas/useScore.ts";

const music = new URL("../public/atlas/music/", import.meta.url);
const scores: Record<Realm, Score> = JSON.parse(
  readFileSync(new URL("scores.json", music), "utf8"),
);

// STREAMINFO is the first mandatory FLAC block. Read only these 42 bytes per
// score. The offline verifier checks the actual PCM on both sides of the cut.
function streamInfo(name: string) {
  const fd = openSync(new URL(name, music), "r");
  const header = Buffer.alloc(42);
  try {
    assert.equal(readSync(fd, header, 0, header.length, 0), header.length, name);
    assert.equal(header.toString("ascii", 0, 4), "fLaC", name);
    assert.equal(header[4] & 127, 0, name);
    assert.equal(header.readUIntBE(5, 3), 34, name);
    assert.ok(fstatSync(fd).size > header.length + header.readUIntBE(15, 3), name);
  } finally {
    closeSync(fd);
  }
  // The packed fields occupy 20, 3, 5, and 36 bits respectively.
  const format = header.readBigUInt64BE(18);
  return {
    rate: Number(format >> 44n),
    channels: Number((format >> 41n) & 7n) + 1,
    depth: Number((format >> 36n) & 31n) + 1,
    frames: Number(format & ((1n << 36n) - 1n)),
    pcmDigest: header.toString("hex", 26, 42),
  };
}

test("the Atlas catalog has one distinct stereo score per world", () => {
  const realms = worlds.map(([slug]) => slug);
  assert.equal(realms.length, 24);
  assert.deepEqual(Object.keys(scores).sort(), realms.toSorted());
  assert.deepEqual(readdirSync(music).filter(f => f.endsWith(".flac")).sort(),
    realms.map(slug => slug + ".flac").sort());
  const titles = new Set<string>();
  const recordings = new Set<string>();
  for (const slug of realms) {
    const { title, file, loopStart, loopEnd } = scores[slug];
    assert.equal(file, slug + ".flac");
    assert.ok(title.trim() && !titles.has(title), slug);
    titles.add(title);
    const { rate, channels, depth, frames, pcmDigest } = streamInfo(file);
    assert.deepEqual([rate, channels, depth], [44100, 2, 16], slug);
    assert.ok(!/^0+$/.test(pcmDigest) && !recordings.has(pcmDigest), slug);
    recordings.add(pcmDigest);

    const start = Math.round(loopStart * rate);
    const end = Math.round(loopEnd * rate);
    assert.equal(loopStart, start / rate, slug);
    assert.equal(loopEnd, end / rate, slug);
    assert.ok(start > 0 && end - start >= 50 * rate, slug);
    // Eight bars precede the join. Exactly 100 ms of matching audio
    // follows it for the resampler, outside the audible loop.
    assert.equal(start % 8, 0, slug);
    assert.ok([32, 40].includes((end - start) / (start / 8)), slug);
    assert.equal(frames - end, rate / 10, slug);
  }
});

test("the preview can retry the manifest and share it across all themes", async t => {
  const urls: string[] = [];
  t.mock.method(globalThis, "fetch", async (url: string) => {
    urls.push(url);
    return urls.length === 1 ? new Response(null, { status: 503 }) : Response.json(scores);
  });
  assert.equal(await theme("shrine"), undefined);
  const loaded = await Promise.all(worlds.map(([slug]) => theme(slug)));
  assert.deepEqual(loaded, worlds.map(([slug]) => scores[slug]));
  assert.deepEqual(urls, ["/atlas/music/scores.json", "/atlas/music/scores.json"]);
});

function gallery(t: TestContext) {
  class Source {
    loop = false;
    loopStart = 0;
    loopEnd = 0;
    starts = 0;
    stops = 0;
    start() { this.starts++; }
    stop() { this.stops++; }
    connect() {}
    disconnect() {}
  }
  const sources: Source[] = [];
  const urls: string[] = [];
  const buffer = { duration: 150, numberOfChannels: 2 };
  const device = {
    opens: 0, closes: 0, pauses: 0,
    decode: async () => buffer,
    response: async () => new Response(new Uint8Array([1])),
    status: { enabled: false, busy: false, title: "" },
  };
  class Context {
    currentTime = 0;
    constructor() { device.opens++; }
    async resume() {}
    async suspend() { device.pauses++; }
    async close() { device.closes++; }
    decodeAudioData() { return device.decode(); }
    createGain() {
      return { gain: { linearRampToValueAtTime() {} }, connect() {}, disconnect() {} };
    }
    createBufferSource() {
      const source = new Source();
      sources.push(source);
      return source;
    }
  }
  const previous = Object.getOwnPropertyDescriptor(globalThis, "AudioContext");
  Object.defineProperty(globalThis, "AudioContext", { configurable: true, value: Context });
  t.mock.method(globalThis, "fetch", async (url: string) => {
    if (url.endsWith("/scores.json")) return Response.json(scores);
    urls.push(url);
    return device.response();
  });
  const player = new GalleryPlayer(status => { device.status = status; });
  t.after(() => {
    player.dispose();
    if (previous) Object.defineProperty(globalThis, "AudioContext", previous);
    else Reflect.deleteProperty(globalThis, "AudioContext");
  });
  return { player, sources, device, urls, buffer };
}

test("gallery browsing is silent and a pause preserves only the current source", async t => {
  const { player, device, sources, urls } = gallery(t);
  await player.select("coral");
  assert.equal(device.opens, 0);
  assert.equal(device.status.title, scores.coral.title);
  assert.deepEqual(urls, []);
  await player.toggle();
  await player.toggle();
  assert.equal(device.pauses, 1);
  await player.toggle();
  assert.equal(sources.length, 1);
  assert.equal(sources[0].starts, 1);
  assert.equal(sources[0].loop, true);
  assert.equal(sources[0].loopStart, scores.coral.loopStart);
  assert.equal(sources[0].loopEnd, scores.coral.loopEnd);
  await player.toggle();
  await player.select("shrine");
  assert.equal(sources[0].stops, 1);
  assert.deepEqual(urls, ["/atlas/music/coral.flac"]);
  assert.deepEqual(device.status, { enabled: false, busy: false, title: scores.shrine.title });
  await player.toggle();
  assert.deepEqual(urls, ["/atlas/music/coral.flac", "/atlas/music/shrine.flac"]);
  assert.equal(sources[1].loopEnd, scores.shrine.loopEnd);
});

test("rapid gallery changes serialize decodes and play only the final selection", async t => {
  const { player, device, sources, urls, buffer } = gallery(t);
  const decoding = Promise.withResolvers<void>();
  const delayed = Promise.withResolvers<typeof buffer>();
  device.decode = () => { decoding.resolve(); return delayed.promise; };
  await player.select("glasshouse");
  const original = player.toggle();
  await decoding.promise;
  assert.equal(device.status.busy, true);
  const skipped = player.select("sun-dunes");
  await setImmediate();
  const latest = player.select("honeyvale");
  await setImmediate();
  assert.deepEqual(urls, ["/atlas/music/glasshouse.flac"]);
  device.decode = async () => buffer;
  delayed.resolve(buffer);
  await Promise.all([original, skipped, latest]);
  assert.deepEqual(urls, ["/atlas/music/glasshouse.flac", "/atlas/music/honeyvale.flac"]);
  assert.equal(sources.length, 1);
  assert.equal(sources[0].loopStart, scores.honeyvale.loopStart);
  assert.deepEqual(device.status, { enabled: true, busy: false, title: scores.honeyvale.title });
});

test("gallery playback retries a missing or truncated theme on the next press", async t => {
  const { player, device, sources, urls, buffer } = gallery(t);
  await player.select("aurora");
  const ok = device.response;
  device.response = async () => new Response(null, { status: 503 });
  await player.toggle();
  assert.deepEqual(device.status, { enabled: false, busy: false, title: "Audio unavailable" });
  device.response = ok;
  device.decode = async () => ({ ...buffer, duration: scores.aurora.loopEnd - .1 });
  await player.toggle();
  assert.equal(sources.length, 0);
  device.decode = async () => buffer;
  await player.toggle();
  assert.deepEqual(urls, Array(3).fill("/atlas/music/aurora.flac"));
  assert.equal(sources.length, 1);
  assert.deepEqual(device.status, { enabled: true, busy: false, title: scores.aurora.title });
});

test("leaving the gallery during decode cannot publish or start a stale source", async t => {
  const { player, device, sources, buffer } = gallery(t);
  const decoding = Promise.withResolvers<void>();
  const delayed = Promise.withResolvers<typeof buffer>();
  device.decode = () => { decoding.resolve(); return delayed.promise; };
  await player.select("clockwork");
  const pending = player.toggle();
  await decoding.promise;
  player.dispose();
  const last = device.status;
  delayed.resolve(buffer);
  await pending;
  assert.equal(device.closes, 1);
  assert.equal(device.status, last);
  assert.equal(sources.length, 0);
});
