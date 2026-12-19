import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test, type TestContext } from "node:test";
import { CourtSound } from "../src/trodain/sound.ts";

// Exercise scheduling without a browser, an audio device, or a network.
function setup(t: TestContext) {
  const sources: Source[] = [];
  const requests: AbortSignal[] = [];
  const urls: string[] = [];
  const track = { numberOfChannels: 2, duration: 115.3 };
  const exchange = { numberOfChannels: 2, duration: 9.196625 };
  const promotion = { numberOfChannels: 2, duration: 3 };
  const gain = () => ({
    gain: {
      value: 1, fadeEnd: 0,
      scheduled: [] as [number, number][],
      cancelScheduledValues(at: number) {
        this.scheduled = this.scheduled.filter(([time]) => time < at);
      },
      setTargetAtTime(value: number) { this.value = value; },
      setValueAtTime(value: number, at: number) {
        this.scheduled.push([at, value]);
        this.value = value;
      },
      linearRampToValueAtTime(value: number, end: number) { this.value = value; this.fadeEnd = end; },
    },
    output: undefined as unknown,
    connect(node: unknown) { this.output = node; },
    disconnect() { this.output = undefined; },
  });
  class Source {
    buffer?: typeof track;
    playbackRate = gain().gain;
    loop = false;
    loopStart = 0;
    loopEnd = 0;
    started: number[] = [];
    offset = 0;
    stops = 0;
    stopTime = 0;
    onended?: () => void;
    output?: ReturnType<typeof gain>;
    connect(node: ReturnType<typeof gain>) { this.output = node; }
    disconnect() { this.output = undefined; }
    start(at = 0, offset = 0) { this.started.push(at); this.offset = offset; }
    stop(at = 0) { this.stops++; this.stopTime = at; }
  }
  const device = {
    opened: 0, resumed: 0, closed: 0,
    response: async (url: string) => new Response(new Uint8Array([
      url === "/trodain/promotion.wav" ? 3 : url === "/.runtime/stock.wav" ? 2 : 1,
    ])),
    decode: async (bytes: ArrayBuffer) => [track, exchange, promotion][new Uint8Array(bytes)[0] - 1],
  };
  class Context {
    state = "suspended";
    sampleRate = 44100;
    currentTime = 0;
    constructor() { device.opened++; }
    async resume() { this.state = "running"; device.resumed++; }
    async close() { this.state = "closed"; device.closed++; }
    createGain = gain;
    createBuffer(_: number, n: number) { return { getChannelData: () => new Float32Array(n) }; }
    createBufferSource() { const node = new Source(); sources.push(node); return node; }
    decodeAudioData(bytes: ArrayBuffer) { return device.decode(bytes); }
  }
  const previous = Object.getOwnPropertyDescriptor(globalThis, "AudioContext");
  Object.defineProperty(globalThis, "AudioContext", { configurable: true, value: Context });
  t.after(() => {
    if (previous) Object.defineProperty(globalThis, "AudioContext", previous);
    else Reflect.deleteProperty(globalThis, "AudioContext");
  });
  t.mock.method(globalThis, "fetch", (url: string, options?: { signal: AbortSignal }) => {
    urls.push(url);
    if (options?.signal) requests.push(options.signal);
    return device.response(url);
  });
  const sound = new CourtSound();
  t.after(() => sound.dispose());
  return { sound, sources, requests, device, track, exchange, promotion, urls };
}

test("promotion plays a single orchestral cue over ducked music without restarting the board", async t => {
  const { sound, sources, promotion, urls } = setup(t);
  sound.enable(true);
  await sound.startMusic();
  sound.play("promotion");
  const [board, cue] = sources;
  assert.equal(cue.buffer, promotion);
  assert.equal(cue.loop, false);
  assert.deepEqual(cue.started, [0]);
  const musicBus = board.output!.output as typeof board.output;
  assert.deepEqual(musicBus!.gain.scheduled, [[0, 1], [2.1, .15]]);
  assert.equal(musicBus!.gain.fadeEnd, 3);
  assert.equal(musicBus!.gain.value, 1);
  assert.equal(board.playbackRate.value, 1);
  await sound.setExchangeOpen(true);
  assert.equal(sources[2].output?.output, musicBus);
  assert.equal(cue.output?.output, musicBus!.output);
  sound.enable(false);
  sound.play("promotion");
  assert.equal(sources.length, 3);
  sound.enable(true);
  cue.onended?.();
  assert.equal(cue.output, undefined);
  sound.play("promotion");
  assert.equal(sources[3].buffer, promotion);
  assert.equal(urls.filter(url => url === "/trodain/promotion.wav").length, 1);
  sound.stopMusic();
  assert.equal(sources[3].stops, 1);
});

test("one stereo source plays the opening once and loops only the 56-bar theme", async t => {
  const { sound, sources, requests, device, urls } = setup(t);
  assert.equal(device.opened, 0);
  sound.enable(true);
  assert.equal(device.resumed, 1);
  assert.equal(requests.length, 0, "preview sound controls must not fetch music");
  await Promise.all([sound.startMusic(), sound.startMusic()]);
  assert.deepEqual(urls, ["/trodain/promotion.wav", "/trodain/pennants.flac"]);
  const music = sources[0];
  assert.deepEqual(music.started, [0]);
  assert.equal(music.loop, true);
  assert.equal(music.loopStart, 14.4);
  assert.equal(music.loopEnd, 115.2);
  assert.equal(music.output?.gain.value, .24);
  sound.play("dice");
  const effects = sources[1].output!;
  assert.equal(effects.gain.value, 1);
  sound.enable(false);
  assert.equal(effects.gain.value, 0);
  sound.play("step");
  assert.equal(sources.length, 2);
  sound.enable(true);
  await sound.startMusic();
  assert.equal(effects.gain.value, 1);
  assert.equal(requests.length, 2);
  assert.equal(music.stops, 0);
  assert.deepEqual(music.started, [0]);
  assert.equal(device.opened, 1);
  sound.stopMusic(.18);
  sound.play("victory");
  assert.equal(music.stops, 1);
  assert.equal(music.output?.gain.fadeEnd, .18);
  assert.equal(music.stopTime, .18);
  music.onended?.();
  assert.equal(music.output, undefined);
  assert.equal(sources[2].output, effects);
  sound.dispose();
  assert.equal(device.closed, 1);
});

test("a selected realm plays its own intro once and falls back if its master is missing", async t => {
  const previous = Object.getOwnPropertyDescriptor(globalThis, "location");
  const location = { search: "?realm=aurora" };
  Object.defineProperty(globalThis, "location", { configurable: true, value: location });
  t.after(() => {
    if (previous) Object.defineProperty(globalThis, "location", previous);
    else Reflect.deleteProperty(globalThis, "location");
  });
  const manifest = readFileSync(new URL("../public/atlas/music/scores.json", import.meta.url), "utf8");
  const { aurora } = JSON.parse(manifest);
  const { sound, device, track, sources, urls } = setup(t);
  const response = device.response;
  device.response = async url => {
    if (url === "/atlas/music/scores.json") return new Response(manifest);
    if (url === "/atlas/music/shrine.flac") return new Response(null, { status: 404 });
    return response(url);
  };
  track.duration = aurora.loopEnd + .1;
  sound.enable(true);
  await Promise.all([sound.startMusic(), sound.startMusic()]);
  assert.deepEqual(urls, ["/trodain/promotion.wav", "/atlas/music/scores.json", "/atlas/music/aurora.flac"]);
  assert.equal(sources.length, 1);
  const board = sources[0];
  assert.equal(board.buffer, track);
  assert.equal(board.offset, 0);
  assert.equal(board.loop, true);
  assert.equal(board.loopStart, aurora.loopStart);
  assert.equal(board.loopEnd, aurora.loopEnd);
  assert.ok(board.loopEnd < track.duration);
  await sound.setExchangeOpen(true);
  assert.equal(board.playbackRate.value, 0);
  await sound.setExchangeOpen(false);
  await sound.startMusic();
  assert.equal(board.playbackRate.value, 1);
  assert.deepEqual(board.started, [0]);
  assert.equal(board.stops, 0);
  assert.equal(sources.length, 2);

  sound.stopMusic();
  location.search = "?realm=shrine";
  await sound.startMusic();
  assert.deepEqual(urls.slice(-2), ["/atlas/music/shrine.flac", "/trodain/pennants.flac"]);
  assert.equal(sources.length, 3);
  const fallback = sources[2];
  assert.deepEqual(fallback.started, [0]);
  assert.equal(fallback.loopStart, 14.4);
  assert.equal(fallback.loopEnd, 115.2);
});

test("muting during loading preserves playback and leaving cancels an unfinished fetch", async t => {
  const { sound, sources, requests, device } = setup(t);
  sound.enable(true);
  const pending = sound.startMusic();
  sound.enable(false);
  await pending;
  assert.equal(sources.length, 1);
  sound.enable(true);
  assert.equal(sources[0].stops, 0);
  sound.stopMusic();
  const blocked = Promise.withResolvers<Response>();
  device.response = () => blocked.promise;
  const next = sound.startMusic();
  sound.dispose();
  assert.equal(requests[2].aborted, true);
  assert.equal(requests[3].aborted, true);
  blocked.resolve(new Response());
  await next;
  assert.equal(sources.length, 1);
});

test("a late decode cannot overwrite a rematch or replay its introduction", async t => {
  const { sound, sources, device, track } = setup(t);
  const decoding = Promise.withResolvers<void>();
  const delayed = Promise.withResolvers<typeof track>();
  device.decode = () => { decoding.resolve(); return delayed.promise; };
  sound.enable(true);
  const earlier = sound.startMusic();
  await decoding.promise;
  sound.dispose();
  device.decode = async () => track;
  sound.enable(true);
  await sound.startMusic();
  delayed.resolve(track);
  await earlier;
  assert.equal(sources.length, 1);
  assert.equal(sources[0].stops, 0);
  assert.equal(device.closed, 1);
});

test("an unavailable asset or unsupported decoder leaves gameplay cues available", async t => {
  const { sound, device, sources } = setup(t);
  sound.enable(true);
  device.response = async () => new Response(null, { status: 404 });
  await sound.startMusic();
  device.response = async () => { throw new Error("offline"); };
  await sound.startMusic();
  device.response = async () => new Response(new Uint8Array(2));
  device.decode = async () => { throw new Error("unsupported codec"); };
  await sound.startMusic();
  sound.play("step");
  assert.equal(sources.length, 1);
  assert.equal(sources[0].loop, false);
});

test("the exchange freezes Pennants, loops only the WAV body and restarts from cache", async t => {
  const { sound, sources, exchange, urls } = setup(t);
  sound.enable(true);
  await sound.startMusic();
  const board = sources[0];
  await Promise.all([sound.setExchangeOpen(true), sound.setExchangeOpen(true)]);
  assert.deepEqual(urls, ["/trodain/promotion.wav", "/trodain/pennants.flac", "/.runtime/stock.wav"]);
  assert.equal(sources.length, 2);
  const stock = sources[1];
  assert.equal(stock.buffer, exchange);
  assert.deepEqual(stock.started, [0]);
  assert.equal(stock.offset, 0);
  assert.equal(stock.loop, true);
  assert.equal(stock.loopStart, 14336 / 32000);
  assert.equal(stock.loopEnd, 291092 / 32000);
  assert.ok(stock.loopEnd < exchange.duration, "exclude the postroll");
  assert.equal(board.output?.gain.value, 0);
  assert.equal(board.playbackRate.value, 0);
  assert.ok(board.output!.gain.fadeEnd > 0);
  assert.deepEqual(board.playbackRate.scheduled, [[board.output!.gain.fadeEnd, 0]]);
  assert.equal(board.stops, 0);
  sound.play("click");
  const master = sources[2].output!;
  assert.equal(stock.output?.output, board.output?.output);
  assert.equal((board.output?.output as typeof master).output, master);
  sound.enable(false);
  assert.equal(master.gain.value, 0);
  await sound.setExchangeOpen(false);
  assert.equal(stock.stops, 1);
  assert.equal(board.playbackRate.value, 1);
  assert.deepEqual(board.playbackRate.scheduled, [[0, 1]], "cancel the pending freeze on quick exit");
  assert.equal(board.output?.gain.value, .24);
  assert.deepEqual(board.started, [0]);
  assert.equal(master.gain.value, 0);
  await sound.setExchangeOpen(true);
  assert.equal(urls.length, 3);
  const reopened = sources[3];
  assert.equal(reopened.buffer, exchange);
  assert.deepEqual(reopened.started, [0]);
  assert.equal(reopened.offset, 0);
  assert.equal(reopened.output?.output, board.output?.output);
  assert.equal(board.playbackRate.value, 0);
  assert.equal(master.gain.value, 0);
  sound.enable(true);
  assert.equal(master.gain.value, 1);
  assert.equal(reopened.stops, 0);
  sound.stopMusic(.18);
  assert.equal(reopened.stops, 1);
  assert.equal(board.stops, 1);
});

for (const problem of ["missing", "mono", "truncated"]) {
  test(`a ${problem} stock track leaves the board music and effects running`, async t => {
    const { sound, sources, device, urls, exchange } = setup(t);
    sound.enable(true);
    await sound.startMusic();
    if (problem === "missing") device.response = async () => new Response(null, { status: 404 });
    if (problem === "mono") exchange.numberOfChannels = 1;
    if (problem === "truncated") exchange.duration = 291091 / 32000;
    await sound.setExchangeOpen(true);
    assert.equal(urls[2], "/.runtime/stock.wav");
    assert.equal(sources.length, 1);
    assert.equal(sources[0].playbackRate.value, 1);
    assert.equal(sources[0].output?.gain.value, .24);
    assert.equal(sources[0].stops, 0);
    sound.play("stock");
    assert.equal(sources[1].loop, false);
  });
}

test("closing the exchange during decode keeps the board audible and caches the result", async t => {
  const { sound, sources, device, exchange, urls } = setup(t);
  sound.enable(true);
  await sound.startMusic();
  const decoding = Promise.withResolvers<void>();
  const delayed = Promise.withResolvers<typeof exchange>();
  device.decode = () => { decoding.resolve(); return delayed.promise; };
  const pending = sound.setExchangeOpen(true);
  await decoding.promise;
  assert.equal(sources[0].playbackRate.value, 1);
  assert.equal(sources[0].output?.gain.value, .24);
  await sound.setExchangeOpen(false);
  delayed.resolve(exchange);
  await pending;
  assert.equal(sources.length, 1);
  assert.equal(sources[0].playbackRate.value, 1);
  assert.equal(sources[0].output?.gain.value, .24);
  await sound.setExchangeOpen(true);
  assert.equal(urls.length, 3);
  assert.equal(sources[1].buffer, exchange);
});

test("a late Pennants decode starts frozen until the exchange closes", async t => {
  const { sound, sources, track, exchange, device } = setup(t);
  sound.enable(true);
  const decoding = Promise.withResolvers<void>();
  const delayed = Promise.withResolvers<typeof track>();
  device.decode = () => { decoding.resolve(); return delayed.promise; };
  const pending = sound.startMusic();
  await decoding.promise;
  device.decode = async () => exchange;
  await sound.setExchangeOpen(true);
  delayed.resolve(track);
  await pending;
  assert.equal(sources[0].buffer, exchange);
  const board = sources[1];
  assert.equal(board.buffer, track);
  assert.equal(board.playbackRate.value, 0);
  assert.equal(board.output?.gain.value, 0);
  await sound.setExchangeOpen(false);
  assert.equal(board.playbackRate.value, 1);
  assert.equal(board.output?.gain.value, .24);
});

test("leaving a match prevents a late exchange response from stealing the rematch", async t => {
  const { sound, sources, requests, device, track } = setup(t);
  sound.enable(true);
  await sound.startMusic();
  const blocked = Promise.withResolvers<Response>();
  const response = device.response;
  device.response = () => blocked.promise;
  const pending = sound.setExchangeOpen(true);
  sound.stopMusic();
  assert.equal(requests[2].aborted, true);
  device.response = response;
  await sound.startMusic();
  blocked.resolve(await response("/.runtime/stock.wav"));
  await pending;
  assert.equal(sources.length, 2);
  assert.equal(sources[1].buffer, track);
  assert.equal(sources[1].playbackRate.value, 1);
  assert.equal(sources[1].output?.gain.value, .24);
});
