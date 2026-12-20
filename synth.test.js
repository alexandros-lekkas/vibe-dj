const { test } = require("node:test");
const assert = require("node:assert/strict");
global.sampleRate = 48000;
global.currentTime = 0;
global.AudioWorkletProcessor = class {
  port = {
    messages: [],
    postMessage(data) {
      this.messages.push(data);
    },
  };
};
let Synth;
global.registerProcessor = (_, processor) => {
  Synth = processor;
};
require("./synth.js");

test("latest score replaces the loop exactly on a beat and can be stopped", () => {
  const player = new Synth();
  const send = (data) => player.port.onmessage({ data });
  const score = {
    id: 1,
    loop: true,
    type: "play",
    at: 0,
    beat: 24000,
    beats: 4,
    length: 96000,
    notes: [],
  };
  const process = (frames) => {
    const l = new Float32Array(frames);
    player.process([], [[l, new Float32Array(frames)]]);
    global.currentTime += frames / sampleRate;
    return l;
  };
  send(score);
  process(20000);
  send({ ...score, type: "queue", id: 2 });
  send({
    ...score,
    type: "queue",
    id: 3,
    notes: [
      {
        start: 24000,
        part: 0,
        end: 18000,
        duration: 6000,
        velocity: 1,
        left: 1,
        right: 1,
      },
    ],
  });
  const audio = process(4096);
  assert.equal(audio.slice(0, 4000).some(Boolean), false);
  assert.ok(audio.slice(4000).some((x) => Math.abs(x) > 0.1));
  assert.deepEqual(
    player.port.messages.map((m) => m.id),
    [1, 3],
  );
  assert.equal(player.frame, 24096);
  send({ type: "stop" });
  assert.equal(process(128).some(Boolean), false);
});

test("a sampled lane beyond the original six supports mute", () => {
  const player = new Synth();
  const send = (data) => player.port.onmessage({ data });
  const levels = Array(17).fill(1);
  send({ type: "bank", sounds: { rim: new Float32Array(8192).fill(0.5) } });
  send({ type: "mix", levels });
  send({
    type: "play",
    at: 0,
    count: 17,
    id: 4,
    loop: true,
    length: 16000,
    beat: 4000,
    beats: 4,
    notes: [
      {
        start: 0,
        part: 16,
        end: 8192,
        duration: 1000,
        velocity: 1,
        volume: 1,
        speed: 1,
        drum: true,
        sample: "rim",
        left: 1,
        right: 1,
      },
    ],
  });
  const left = new Float32Array(2048),
    right = left.slice();
  player.process([], [[left, right]]);
  assert.ok(left[100] > 0.3);
  levels[16] = 0;
  send({ type: "mix", levels });
  player.process([], [[left, right]]);
  assert.ok(Math.abs(left[2047]) < 0.001);
});
