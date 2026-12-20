const sounds = {},
  pendingSamples = new Map();
let kits,
  grooves,
  library = {};
async function loadBank() {
  [kits, library, grooves] = await Promise.all(
    ["/kits", "/library", "/grooves.json"].map(async (path) =>
      (await get(path)).json(),
    ),
  );
}
async function sample(name) {
  if (sounds[name]) return sounds[name];
  if (!pendingSamples.has(name)) {
    const task = get("/samples/" + name)
      .then((r) => r.arrayBuffer())
      .then((data) => ctx.decodeAudioData(data))
      .then((buffer) => (sounds[name] = buffer.getChannelData(0)))
      .finally(() => pendingSamples.delete(name));
    pendingSamples.set(name, task);
  }
  return pendingSamples.get(name);
}
async function ensureSamples(score) {
  const names = new Set();
  for (const [p, notes] of Object.entries(score.tracks)) {
    if (!notes.length) continue;
    const chosen = library[score.instruments[p]];
    const i = baseParts.indexOf(p);
    if (chosen) names.add(chosen[0]);
    else if (p === "hats") {
      for (const [, , pitch] of notes)
        names.add(kits[score.genre][pitch === 46 ? 3 : 2][0]);
    } else names.add(kits[score.genre][i > 2 ? i + 1 : i][0]);
  }
  const bank = {};
  await Promise.all(
    [...names].map(async (name) => {
      try {
        bank[name] = await sample(name);
      } catch (error) {
        console.warn("Using synth fallback", name, error);
      }
    }),
  );
  return bank;
}
function assignSound(note, genre, choice) {
  const index =
    note.part < 2
      ? note.part
      : note.part === 2
        ? note.pitch === 46
          ? 3
          : 2
        : note.part + 1;
  const [sample, root, volume] =
    library[choice] || (kits[genre] || kits.House)[index] || kits.House[6];
  note.sample = sample;
  note.drum = !root;
  note.volume = volume;
  note.speed = root ? 2 ** ((note.pitch - root) / 12) : 1;
  if (!root && sounds[sample]) note.end = sounds[sample].length;
}
function tune(s, keyName) {
  const from = keys.indexOf(s.key),
    to = keys.indexOf(keyName);
  if (from < 0 || to < 0) return;
  const shift = ((to - from + 30) % 12) - 6;
  const scale = to >= 12 ? [0, 2, 3, 5, 7, 8, 10] : [0, 2, 4, 5, 7, 9, 11];
  for (const [lane, notes] of Object.entries(s.tracks)) {
    if (
      ["kick", "clap", "hats"].includes(lane) ||
      library[s.instruments?.[lane]]?.[1] === 0
    )
      continue;
    for (const n of notes) {
      const p = n[2] + shift;
      const direction = to >= 12 ? -1 : 1;
      n[2] =
        [p, p + direction, p - direction].find((x) =>
          scale.includes((x - to + 36) % 12),
        ) ?? p;
    }
  }
  s.key = keyName;
}
