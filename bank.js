const sounds = {};
let kits,
  library = {};
async function loadBank() {
  kits = await (await get("/kits")).json();
  library = await (await get("/library")).json();
  const names = new Set(Object.values(library).map((e) => e[0]));
  await Promise.all(
    [...names].map(async (name) => {
      try {
        const data = await (await get("/samples/" + name)).arrayBuffer();
        sounds[name] = (await ctx.decodeAudioData(data)).getChannelData(0);
      } catch (e) {
        console.warn("Using synth fallback", name, e);
      }
    }),
  );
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
