// Sons sintetizados no navegador: sem arquivos de áudio para baixar ou licenciar.

export type Sound = "deal" | "card" | "chips" | "tick" | "allIn" | "win" | "allInWin";

const KEY = "poker-arena:som";
let enabled = localStorage.getItem(KEY) !== "off";
let context: AudioContext | null = null;
let noise: AudioBuffer | null = null;
const lastPlayed: Partial<Record<Sound, number>> = {};

export const soundEnabled = () => enabled;

export function setSoundEnabled(value: boolean) {
  enabled = value;
  localStorage.setItem(KEY, value ? "on" : "off");
}

function audio(): AudioContext {
  context ??= new AudioContext();
  return context;
}

// O navegador só libera o áudio depois de um clique ou de uma tecla.
const unlock = () => {
  if (enabled && audio().state === "suspended") void audio().resume();
};
addEventListener("pointerdown", unlock);
addEventListener("keydown", unlock);

function envelope(ctx: AudioContext, at: number, duration: number, volume: number): GainNode {
  const gain = ctx.createGain();
  gain.gain.setValueAtTime(volume, at);
  gain.gain.exponentialRampToValueAtTime(0.001, at + duration);
  gain.connect(ctx.destination);
  return gain;
}

function tone(ctx: AudioContext, at: number, hz: number, duration: number, volume: number) {
  const osc = ctx.createOscillator();
  osc.type = "triangle";
  osc.frequency.value = hz;
  osc.connect(envelope(ctx, at, duration, volume));
  osc.start(at);
  osc.stop(at + duration);
}

/** Ruído filtrado: o atrito de uma carta ou o estalo de uma ficha. */
function hiss(ctx: AudioContext, at: number, hz: number, duration: number, volume: number) {
  if (!noise) {
    noise = ctx.createBuffer(1, ctx.sampleRate / 2, ctx.sampleRate);
    const data = noise.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  }
  const source = ctx.createBufferSource();
  source.buffer = noise;
  const filter = ctx.createBiquadFilter();
  filter.type = "bandpass";
  filter.frequency.value = hz;
  source.connect(filter).connect(envelope(ctx, at, duration, volume));
  source.start(at);
  source.stop(at + duration);
}

function chips(ctx: AudioContext, at: number, count: number) {
  for (let i = 0; i < count; i++) {
    const when = at + i * 0.045 + Math.random() * 0.015;
    tone(ctx, when, 2600 + Math.random() * 900, 0.05, 0.12);
    hiss(ctx, when, 6000, 0.025, 0.25);
  }
}

const recipes: Record<Sound, (ctx: AudioContext, at: number) => void> = {
  deal: (ctx, at) => [0, 1, 2, 3].forEach((i) => hiss(ctx, at + i * 0.11, 2500, 0.09, 0.35)),
  card: (ctx, at) => hiss(ctx, at, 2200, 0.13, 0.35),
  chips: (ctx, at) => chips(ctx, at, 3),
  tick: (ctx, at) => tone(ctx, at, 1100, 0.08, 0.2),
  allIn: (ctx, at) => {
    chips(ctx, at, 10);
    [220, 330, 440].forEach((hz, i) => tone(ctx, at + i * 0.12, hz, 0.3, 0.22));
  },
  win: (ctx, at) => [523, 659, 784].forEach((hz, i) => tone(ctx, at + i * 0.09, hz, 0.25, 0.2)),
  allInWin: (ctx, at) => {
    [523, 659, 784, 1047, 784, 1047].forEach((hz, i) => tone(ctx, at + i * 0.12, hz, 0.35, 0.25));
    chips(ctx, at + 0.2, 14);
  },
};

export function play(sound: Sound, delay = 0) {
  if (!enabled) return;
  const ctx = audio();
  if (ctx.state !== "running") return;
  // Com várias mesas, o mesmo som ao mesmo tempo só toca uma vez.
  const at = ctx.currentTime + delay;
  if (Math.abs(at - (lastPlayed[sound] ?? -1)) < 0.08) return;
  lastPlayed[sound] = at;
  recipes[sound](ctx, at);
}
