const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { runInNewContext } = require("node:vm");
const arrange = runInNewContext(
  readFileSync(__dirname + "/arrange.js", "utf8") + "\narrangeSong",
  { structuredClone, library: { "Side stick": ["rim", 0, 0.5] } },
);
const loop = () => ({
  bpm: 128,
  bars: 4,
  key: "B minor",
  genre: "House",
  swing: 0.12,
  tracks: {
    kick: [],
    clap: [],
    hats: [],
    bass: [],
    keys: [],
    lead: [
      [0, 4, 71, 0.9],
      [8, 2, 69, 0.8],
      [54, 8, 66, 0.7],
    ],
  },
  gain: { lead: 1.2 },
  instruments: { lead: "Flute" },
});
test("arrangements keep the source, original hook and instrument settings", () => {
  for (const style of ["Pop", "Club", "Short"]) {
    const score = loop();
    const song = arrange(score, style);
    assert.deepEqual(score, loop());
    assert.equal(song.bars, style === "Short" ? 32 : 96);
    for (const p of ["gain", "instruments", "genre", "key", "swing", "bpm"])
      assert.deepEqual(song[p], score[p]);
    assert.equal(song.markers[0].bar, 0);
    const start =
      song.markers.find(
        (m) => m.name === (style === "Club" ? "Drop" : "Chorus"),
      ).bar * 16;
    const hook = song.tracks.lead.filter(([t]) => t >= start && t < start + 64);
    assert.deepEqual(
      Array.from(hook, ([t, ...rest]) => [t - start, ...rest]),
      score.tracks.lead,
    );
    assert.ok(song.tracks.clap.some(([t]) => t === start - 5));
    assert.ok(
      Object.values(song.tracks)
        .flat()
        .every(([t]) => t < start - 4 || t >= start),
    );
    assert.equal(song.tracks.bass.at(-1)[2] % 12, 11);
    assert.ok(
      Object.values(song.tracks)
        .flat()
        .every(([t, d]) => t + d < song.bars * 16),
    );
  }
});
test("sparse riffs receive a genre groove and drum loops gain pitched backing", () => {
  const groove = {
    kick: "X.......x.......",
    clap: "....X.......X...",
    hats: "..O.......x.....",
  };
  const score = loop();
  score.tracks.lead = [];
  score.tracks.rim = [[4, 1, 37, 0.7]];
  score.instruments.rim = "Side stick";
  const song = arrange(score, "Pop", groove);
  const chorus = song.markers.find((m) => m.name === "Chorus").bar * 16;
  assert.ok(song.tracks.keys.length && song.tracks.bass.length);
  assert.ok(song.tracks.hats.some(([t, , n]) => t === chorus + 2 && n === 46));
  assert.ok(song.tracks.rim.some(([t]) => t === chorus + 4));
  const bridge = song.markers.find((m) => m.name === "Bridge").bar * 16;
  assert.ok(!song.tracks.rim.some(([t]) => t === bridge + 4));
});
test("short and slow arrangements retain late pickups and valid note ranges", () => {
  for (const bars of [1, 3, 16, 32])
    for (const bpm of [20, 72, 139, 400]) {
      const score = loop();
      score.bars = bars;
      score.bpm = bpm;
      score.tracks.lead = [[bars * 16 - 1, 4, 79, 1]];
      const song = arrange(score, "Short");
      assert.ok(song.tracks.lead.length);
      assert.ok(
        song.markers.every(
          (m, i, a) => m.bar < song.bars && (!i || a[i - 1].bar < m.bar),
        ),
      );
      for (const notes of Object.values(song.tracks)) {
        let last = -1;
        for (const [t, d, n, v] of notes) {
          assert.ok(
            t >= last &&
              t >= 0 &&
              d >= 1 &&
              t + d <= song.bars * 16 &&
              n >= 0 &&
              n <= 127 &&
              v > 0 &&
              v <= 1,
          );
          last = t;
        }
      }
    }
});
test("invalid loops, forms and overlong projects fail before replacing music", () => {
  const score = loop();
  assert.throws(() => arrange(score, "Other"), /form/);
  assert.throws(() => arrange({ ...score, bars: 33 }, "Club"), /32/);
  score.tracks.lead = [];
  assert.throws(() => arrange(score, "Pop"), /notes/);
  score.tracks.lead = Array(4000).fill([0, 1, 60, 1]);
  assert.throws(() => arrange(score, "Pop"), /Too many notes/);
});
