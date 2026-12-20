// Durations in four-bar phrases at 128 bpm. Scale the form to the song's tempo.
const songForms = {
  Pop: [
    ["Intro", 2],
    ["Verse", 4],
    ["Lift", 2],
    ["Chorus", 4],
    ["Verse 2", 4],
    ["Bridge", 2],
    ["Final chorus", 4],
    ["Outro", 2],
  ],
  Club: [
    ["Mix in", 4],
    ["Groove", 4],
    ["Build", 2],
    ["Drop", 4],
    ["Break", 2],
    ["Rebuild", 2],
    ["Final drop", 4],
    ["Mix out", 2],
  ],
  Short: [
    ["Intro", 1],
    ["Verse", 2],
    ["Lift", 1],
    ["Chorus", 3],
    ["Outro", 1],
  ],
};

function arrangeSong(score, style, groove) {
  if (!Object.hasOwn(songForms, style)) throw Error("Choose a song form.");
  if (!Number.isInteger(score.bars) || score.bars < 1 || score.bars > 32)
    throw Error("Arrange a loop of 1–32 bars. Undo to return to your loop.");
  const source = structuredClone(score);
  const { tracks, bars, key, bpm } = source;
  const active = (lane) => tracks[lane]?.some((n) => n[3] !== 0);
  if (!Object.keys(tracks).some(active))
    throw Error("Add notes or a hum before arranging.");
  const isDrum = (lane) =>
    ["kick", "clap", "hats"].includes(lane) ||
    (typeof library !== "undefined" &&
      library[source.instruments?.[lane]]?.[1] === 0);

  // Keep existing performances. Supply the missing pulse and harmony for a
  // solo hum, or a tonal foundation for an isolated drum pattern.
  const tonic = "C C# D D# E F F# G G# A A# B"
    .split(" ")
    .indexOf(key.split(" ")[0]);
  const intervals = key.endsWith("minor")
    ? [0, 2, 3, 5, 7, 8, 10]
    : [0, 2, 4, 5, 7, 9, 11];
  const degree = (i) => tonic + intervals[i % 7] + 12 * Math.floor(i / 7);
  const bassPitch = (i) => 33 + ((degree(i) + 3) % 12);
  const melody = Object.keys(tracks).filter((p) => !isDrum(p) && active(p));
  const needBass = !active("bass");
  const needChords = !melody.length;
  const cycle = bars < 3 ? 4 : bars;
  const patterns = groove || {
    kick: "X...X...X...X...",
    clap: "....X.......X...",
    hats: "..X...X...X...Ox",
  };
  const lengths = {};
  for (const p of Object.keys(tracks)) lengths[p] = bars;
  for (const [p, pitch] of [
    ["kick", 36],
    ["clap", 39],
    ["hats", 42],
  ]) {
    if (active(p)) continue;
    tracks[p] = [];
    lengths[p] = 1;
    Array.from(patterns[p]).forEach((hit, step) => {
      if (hit !== ".")
        tracks[p].push([
          step,
          1,
          hit === "O" ? 46 : pitch,
          hit === "x" ? 0.32 : 0.76,
        ]);
    });
  }
  if (needBass) {
    tracks.bass = [];
    lengths.bass = cycle;
    if (needChords) {
      tracks.keys = [];
      lengths.keys = cycle;
    }
    const progression = key.endsWith("minor") ? [0, 5, 2, 6] : [0, 4, 5, 3];
    for (let bar = 0; bar < cycle; bar++) {
      const start = (bar % bars) * 16;
      // Prefer roots whose triad contains the longest notes in this bar.
      const weights = Array(12).fill(0);
      for (const p of melody) {
        for (const [a, d, n, v = 0.85] of tracks[p]) {
          const overlap = Math.min(start + 16, a + d) - Math.max(start, a);
          if (overlap > 0) weights[n % 12] += overlap * v;
        }
      }
      const fit = (i) =>
        weights[degree(i) % 12] * 1.1 +
        weights[degree(i + 2) % 12] +
        weights[degree(i + 4) % 12];
      const root = [0, 3, 4, 5, 2, 6].reduce(
        (best, i) => (fit(i) > fit(best) + 1 ? i : best),
        progression[bar % 4],
      );
      const a = bar * 16,
        n = bassPitch(root);
      tracks.bass.push([a, 6, n, 0.74], [a + 10, 4, n, 0.53]);
      if (needChords) {
        for (const i of [root, root + 2, root + 4])
          tracks.keys.push([a + 2, 9, n + 24 + degree(i) - degree(root), 0.56]);
      }
    }
  }

  const result = {
    ...source,
    bars: 0,
    markers: [],
    tracks: Object.fromEntries(Object.keys(tracks).map((p) => [p, []])),
  };
  let count = 0;
  const form = songForms[style];
  const total = Math.round(bpm * (style === "Short" ? 0.25 : 0.75));
  const units = form.reduce((sum, [, weight]) => sum + weight, 0);
  // Reserve a complete playthrough, including a pickup late in a long loop.
  const full = style === "Club" ? "Drop" : "Chorus";
  const weight = form.find(([name]) => name === full)[1];
  const hookBars =
    cycle * Math.max(1, Math.round((total * weight) / units / cycle));
  const quantum = total < 64 ? 2 : 4;
  let target = 0;
  for (const [name, size] of form) {
    target +=
      name === full ? hookBars : (size * (total - hookBars)) / (units - weight);
    const length =
      name === full
        ? hookBars
        : Math.max(
            quantum,
            Math.round((target - result.bars) / quantum) * quantum,
          );
    const offset = result.bars * 16,
      steps = length * 16;
    result.markers.push({ bar: result.bars, name });
    result.bars += length;
    const occupied = new Uint8Array(length);
    function add(p, note) {
      if (++count > 24000)
        throw Error("Too many notes. Try a shorter form or thin out the loop.");
      result.tracks[p].push(note);
      const t = note[0] - offset;
      if (note[3] > 0)
        occupied.fill(1, Math.floor(t / 16), Math.ceil((t + note[1]) / 16));
    }
    const intro = name === "Intro" || name === "Mix in";
    const verse = ["Verse", "Verse 2", "Groove"].includes(name);
    const build = ["Build", "Rebuild", "Lift"].includes(name);
    const bridge = name === "Bridge" || name === "Break";
    const outro = name === "Outro" || name === "Mix out";
    const finale = name.startsWith("Final");

    for (const [p, notes] of Object.entries(tracks)) {
      const period = lengths[p] * 16;
      const drums = isDrum(p);
      const core = ["kick", "clap", "hats", "bass", "keys"].includes(p);
      for (let repeat = 0; repeat < steps; repeat += period) {
        for (const [a, d, n, v = 0.85] of notes) {
          const t = repeat + a,
            x = t / steps;
          if (t >= steps) continue;
          let level = 1;
          if (intro) {
            if (style === "Club" ? !drums && x < 0.5 : p === "kick" && x < 0.5)
              continue;
            if (!core || (["clap", "bass"].includes(p) && x < 0.5)) continue;
            level = 0.55 + 0.38 * x;
          } else if (verse) {
            // Alternate two-bar vocal spaces with short instrumental answers.
            if (
              !core &&
              (drums
                ? x < 0.5
                : name === "Verse 2"
                  ? t % 64 >= 32
                  : t % 64 < 32)
            )
              continue;
            level = p === "lead" ? 0.72 : 0.88;
          } else if (bridge) {
            if (drums || (p === "bass" && x < 0.5)) continue;
            level = 0.7;
          } else if (build) {
            if (
              t >= steps - 4 ||
              (!core && x < 0.5) ||
              (p === "clap" && t >= steps - 32)
            )
              continue;
            level = 0.64 + 0.36 * x;
          } else if (outro) {
            if (
              !core ||
              t >= steps - 16 ||
              (x > 0.5 && !["kick", "keys", "hats"].includes(p))
            )
              continue;
            level = 0.9 - 0.64 * x;
          } else if (finale) {
            // Open the last hook in half-time, then bring back the full kit.
            if (p === "kick" && (t >= steps - 4 || (x < 0.25 && t % 8 >= 4)))
              continue;
            if (p === "hats" && x < 0.25 && t % 4 !== 2) continue;
            if (p === "bass" && t % 16 === 0) level = 1.08;
          }
          const end = build ? steps - 4 : outro ? steps - 16 : steps;
          add(p, [offset + t, Math.min(d, end - t), n, Math.min(1, v * level)]);
        }
      }
    }
    if (build) {
      // Quarter notes tighten to sixteenths, then leave a beat of silence.
      for (
        let t = steps - 32;
        t < steps - 4;
        t += t < steps - 16 ? 4 : t < steps - 8 ? 2 : 1
      )
        add("clap", [offset + t, 1, 39, 0.25 + (0.6 * (t + 32 - steps)) / 28]);
    }
    if (bridge || intro) {
      // A late pickup or bass-only source can leave the entire break empty.
      for (let bar = 0; bar < length; bar++) {
        if (!occupied[bar])
          add("bass", [offset + bar * 16, 10, bassPitch(0), 0.4]);
      }
    }
    if (outro) {
      const last = offset + steps - 16;
      add("kick", [last, 1, 36, 0.64]);
      add("bass", [last, 7, bassPitch(0), 0.6]);
      if (active("keys")) {
        for (const i of [0, 2, 4])
          add("keys", [last, 10, 48 + degree(i), 0.52]);
      }
    }
  }
  for (const notes of Object.values(result.tracks))
    notes.sort((a, b) => a[0] - b[0]);
  return result;
}
