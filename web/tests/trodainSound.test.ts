import assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import { CourtSound } from "../src/trodain/sound.ts";

// Exercise scheduling without a browser, an audio device, or a network.
function setup(t: TestContext) {
  const sources: Source[] = [];
  const requests: AbortSignal[] = [];
  const gain = () => ({
    gain: {
      value: 1, fadeEnd: 0,
      setTargetAtTime(value: number) { this.value = value; },
      setValueAtTime(value: number) { this.value = value; },
      linearRampToValueAtTime(value: number, end: number) { this.value = value; this.fadeEnd = end; },
    },
    connect() {}, disconnect() {},
  });
  class Source {
    loop = false;
    loopStart = 0;
    loopEnd = 0;
    started: number[] = [];
    stops = 0;
    stopTime = 0;
    onended?: () => void;
    output?: ReturnType<typeof gain>;
    connect(node: ReturnType<typeof gain>) { this.output = node; }
    disconnect() { this.output = undefined; }
    start(at = 0) { this.started.push(at); }
    stop(at = 0) { this.stops++; this.stopTime = at; }
  }
  const track = { numberOfChannels: 2, duration: 115.3 };
  const device = {
    opened: 0, resumed: 0, closed: 0,
    response: async () => new Response(new Uint8Array([1, 2, 3])),
    decode: async () => track,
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
    decodeAudioData() { return device.decode(); }
  }
  const previous = Object.getOwnPropertyDescriptor(globalThis, "AudioContext");
  Object.defineProperty(globalThis, "AudioContext", { configurable: true, value: Context });
  t.after(() => {
    if (previous) Object.defineProperty(globalThis, "AudioContext", previous);
    else Reflect.deleteProperty(globalThis, "AudioContext");
  });
  t.mock.method(globalThis, "fetch", (url: string, options: { signal: AbortSignal }) => {
    assert.equal(url, "/trodain/pennants.flac");
    requests.push(options.signal);
    return device.response();
  });
  const sound = new CourtSound();
  t.after(() => sound.dispose());
  return { sound, sources, requests, device, track };
}

test("one stereo source plays the opening once and loops only the 56-bar theme", async t => {
  const { sound, sources, requests, device } = setup(t);
  assert.equal(device.opened, 0);
  sound.enable(true);
  assert.equal(device.resumed, 1);
  assert.equal(requests.length, 0, "preview sound controls must not fetch music");
  await Promise.all([sound.startMusic(), sound.startMusic()]);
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
  assert.equal(requests.length, 1);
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
  assert.equal(requests[1].aborted, true);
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
