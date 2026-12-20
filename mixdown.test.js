const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { runInNewContext } = require("node:vm");

const studio = { Blob };
runInNewContext(readFileSync(__dirname + "/mixdown.js", "utf8"), studio);

test("WAV includes the device rate and interleaved, clipped 16-bit stereo", async () => {
  const wav = studio.stereoWav({
    sampleRate: 44100,
    length: 3,
    getChannelData: (channel) => (channel ? [-1, 2, 0.25] : [1, 0, -0.25]),
  });
  const data = Buffer.from(await wav.arrayBuffer());
  assert.equal(wav.type, "audio/wav");
  assert.equal(data.toString("ascii", 0, 4), "RIFF");
  assert.equal(data.readUInt32LE(4), data.length - 8);
  assert.equal(data.toString("ascii", 8, 16), "WAVEfmt ");
  assert.equal(data.readUInt16LE(20), 1);
  assert.equal(data.readUInt16LE(22), 2);
  assert.equal(data.readUInt32LE(24), 44100);
  assert.equal(data.readUInt32LE(28), 44100 * 4);
  assert.equal(data.readUInt16LE(32), 4);
  assert.equal(data.readUInt16LE(34), 16);
  assert.equal(data.toString("ascii", 36, 40), "data");
  assert.equal(data.readUInt32LE(40), 12);
  assert.deepEqual(
    Array.from({ length: 6 }, (_, i) => data.readInt16LE(44 + 2 * i)),
    [32767, -32767, 0, 32767, -8192, 8192],
  );
});
