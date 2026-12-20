// The audio thread owns the playhead. UI frames and network delays never clock notes.
const tau = 2 * Math.PI;
const rate = sampleRate;
class LiveSynth extends AudioWorkletProcessor {
  constructor() {
    super();
    this.voices = [];
    this.duck = 0;
    this.bank = {};
    this.levels = new Float32Array(6).fill(1);
    this.target = this.levels.slice();
    this.running = false;
    this.port.onmessage = ({ data }) => {
      if (data.type === "bank") this.bank = data.sounds;
      if (data.type === "mix") {
        this.ensureSize(data.levels.length);
        this.target.fill(1);
        this.target.set(data.levels);
      }
      if (data.type === "stop") {
        this.running = false;
        this.next = null;
        this.voices.length = 0;
      }
      if (data.type === "play") {
        this.running = true;
        this.next = null;
        this.voices.length = 0;
        this.install(data, Math.round(data.at * rate));
      }
      if (data.type === "queue") {
        this.next = data;
        const beat = this.score.beat;
        this.boundary = Math.floor(this.frame / beat) + 1;
      }
    };
  }
  ensureSize(size) {
    if (this.levels.length >= size) return;
    const levels = new Float32Array(size).fill(1);
    levels.set(this.levels);
    this.levels = levels;
    this.target = levels.slice();
  }
  install(score, frame) {
    this.ensureSize(score.count || 6);
    this.score = score;
    this.frame = frame;
    this.index = 0;
    for (const note of score.notes) {
      if (note.start >= frame) break;
      if (note.start + note.duration > frame)
        this.trigger(note, frame - note.start);
      this.index++;
    }
    this.port.postMessage({
      id: score.id,
      origin: currentTime + (this.sampleIndex || 0) / rate - frame / rate,
    });
  }
  trigger(note, age = 0) {
    if (note.part === 0)
      this.duck = Math.min(1, note.velocity) * Math.exp(-age / (rate * 0.068));
    if (note.part === 2)
      for (const other of this.voices)
        if (other.note.part === 2) other.releasing = true;
    const clip = this.bank[note.sample];
    this.voices.push({ clip, note, age, noise: 0, prev: 0, body: 0, fade: 1 });
  }
  process(_, outputs) {
    if (!this.running) return true;
    const [left, right] = outputs[0];
    for (let i = 0; i < left.length; i++) {
      this.sampleIndex = i;
      if (
        this.next &&
        this.frame >= Math.round(this.boundary * this.score.beat)
      ) {
        for (const v of this.voices) v.releasing = true;
        this.install(
          this.next,
          Math.round((this.boundary % this.next.beats) * this.next.beat),
        );
        this.next = null;
      }
      const s = this.score;
      if (this.frame >= s.length) {
        if (!s.loop) {
          this.running = false;
          this.port.postMessage({ ended: true, id: s.id });
          break;
        }
        this.index = 0;
        this.frame = 0;
      }
      while (
        this.index < s.notes.length &&
        s.notes[this.index].start <= this.frame
      ) {
        this.trigger(s.notes[this.index++]);
      }
      for (let j = 0; j < this.levels.length; j++)
        this.levels[j] += (this.target[j] - this.levels[j]) * 0.005;
      this.duck *= 1 - 1 / (rate * 0.068);
      let l = 0,
        r = 0;
      for (let j = this.voices.length - 1; j >= 0; j--) {
        const v = this.voices[j],
          n = v.note;
        if (v.releasing) v.fade -= 1 / (rate * 0.006);
        if (v.fade <= 0 || v.age >= n.end) {
          this.voices[j] = this.voices[this.voices.length - 1];
          this.voices.pop();
          continue;
        }
        const t = v.age / rate;
        let x;
        if (v.clip) {
          const index = v.age * n.speed;
          const a = Math.floor(index);
          x =
            a + 1 < v.clip.length
              ? v.clip[a] + (v.clip[a + 1] - v.clip[a]) * (index - a)
              : 0;
          x *= n.volume;
          if (!n.drum) {
            x *= Math.exp(
              (-Math.max(0, v.age - n.duration) / rate) *
                (n.part === 3 ? 53 : 19),
            );
            if (n.part === 3) {
              x =
                (x +
                  0.145 *
                    Math.sin(n.freq * t) *
                    Math.min(1, t * 220) *
                    Math.exp(-2 * t)) *
                (1 - 0.64 * this.duck);
            }
          }
        } else if (n.part === 0) {
          // Low B shell with a short beater transient and a saturated second harmonic.
          const phase =
            tau *
            (46.25 * t +
              2.35 * (1 - Math.exp(-66 * t)) +
              0.78 * (1 - Math.exp(-19 * t)));
          const shell =
            Math.sin(phase) + 0.19 * Math.sin(2 * phase) * Math.exp(-14 * t);
          x =
            0.84 * Math.tanh(1.55 * shell) * Math.exp(-8.6 * t) +
            0.095 * Math.sin(phase * 7) * Math.exp(-280 * t);
        } else if (n.part <= 2) {
          const white = Math.random() + Math.random() - 1;
          if (n.part === 1) {
            // A cluster of palms through a midrange band with a short room tail.
            v.body += 0.14 * (white - v.body);
            v.noise += 0.55 * (white - v.noise);
            const burst =
              Math.exp(-160 * t) +
              (t > 0.011 ? 0.85 * Math.exp(-185 * (t - 0.011)) : 0) +
              (t > 0.024 ? 1.08 * Math.exp(-140 * (t - 0.024)) : 0);
            x =
              (v.noise - v.body) * (0.92 * burst + 0.46 * Math.exp(-17 * t)) +
              0.072 * Math.sin(tau * 188 * t) * Math.exp(-44 * t);
          } else {
            // High-passed, inharmonic metal partials. Closed hats choke open hats.
            const metal =
              0.13 * Math.sin(tau * 6281 * t) +
              0.11 * Math.sin(tau * 8971 * t) +
              0.075 * Math.sin(tau * 11279 * t);
            const high = white - v.prev;
            v.prev = white;
            v.noise += 0.68 * (high - v.noise);
            x =
              (v.noise + metal) *
              (0.21 * Math.exp(-t * (n.pitch === 46 ? 13 : 57)) +
                0.14 * Math.exp(-170 * t));
          }
        } else {
          let p = n.freq * t;
          if (n.part === 3) {
            // Short filter sweep and kick ducking keep the pitched attack audible.
            const cutoff = Math.exp(-17 * t);
            p += 0.23 * (1 - Math.exp(-60 * t));
            x =
              0.55 *
              Math.tanh(
                1.24 * Math.sin(p) +
                  (0.29 + 0.38 * cutoff) * Math.sin(2 * p) +
                  (0.12 + 0.24 * cutoff) * Math.sin(3 * p) +
                  0.11 * cutoff * Math.sin(5 * p),
              ) *
              Math.exp(-1.85 * t) *
              (1 - 0.68 * this.duck);
          } else if (n.part === 4) {
            x =
              0.106 *
              (Math.sin(p + 0.85 * Math.sin(2 * p) * Math.exp(-9 * t)) +
                0.48 * Math.sin(p * 1.003)) *
              Math.exp(-2.4 * t);
          } else {
            p += 0.053 * Math.sin(tau * 5 * t);
            x =
              0.24 *
              (Math.sin(p + 1.55 * Math.sin(p) * Math.exp(-12 * t)) +
                0.42 * Math.sin(p * 0.997) +
                0.18 * Math.sin(2 * p)) *
              (0.56 + 0.44 * Math.exp(-6 * t));
          }
          x *=
            Math.min(1, t / 0.006) *
            Math.exp(
              (-Math.max(v.age - n.duration, 0) / rate) *
                (n.part === 3 ? 45 : 15),
            );
        }
        x *=
          v.fade *
          this.levels[n.part] *
          n.velocity *
          Math.min(1, (n.end - v.age) / (rate * 0.01));
        l += x * n.left;
        r += x * n.right;
        v.age++;
      }
      left[i] = Math.tanh(l * 0.68);
      right[i] = Math.tanh(r * 0.68);
      this.frame++;
    }
    this.sampleIndex = 0;
    return true;
  }
}
registerProcessor(
  typeof processorName === "undefined" ? "live-synth" : processorName,
  LiveSynth,
);
