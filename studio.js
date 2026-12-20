// The server supplies a seed and live T3 changes. Song history belongs to this browser.
const storageKey = "vibe:studio:1";
const blank = () => ({
  bars: 4,
  bpm: 124,
  key: "A minor",
  genre: "House",
  swing: 0.08,
  tracks: Object.fromEntries(baseParts.map((p) => [p, []])),
  gain: {},
  instruments: {},
});
let project = JSON.parse(localStorage.getItem(storageKey) || "null") || {
  history: [],
  index: -1,
  source: null,
};
const current = () => project.history[project.index];
function feedback(text) {
  $("#response").textContent = text;
}
function persist() {
  try {
    localStorage.setItem(storageKey, JSON.stringify(project));
  } catch {
    feedback("Storage full. Download your song before closing.");
  }
  $("#undo").disabled = project.index <= 0;
  $("#redo").disabled = project.index >= project.history.length - 1;
}
function clean(raw) {
  const { bpm, bars, genre, key, swing, tracks, instruments, gain } = raw;
  if (
    !Number.isInteger(bars) ||
    bars < 1 ||
    bars > 1024 ||
    !Number.isFinite(bpm) ||
    bpm < 20 ||
    bpm > 400 ||
    !Object.hasOwn(kits, genre) ||
    !keys.includes(key) ||
    !Number.isFinite(swing) ||
    Math.abs(swing) >= 1
  )
    throw Error("Invalid score settings.");
  const result = { ...blank(), bpm, bars, genre, key, swing };
  if (raw.markers?.length) {
    if (!Array.isArray(raw.markers) || raw.markers.length > bars)
      throw Error("Invalid song sections.");
    result.markers = raw.markers.map(({ bar, name }, i) => {
      if (
        !Number.isInteger(bar) ||
        (i === 0 ? bar !== 0 : bar <= raw.markers[i - 1].bar) ||
        bar >= bars ||
        typeof name !== "string" ||
        name.length > 50
      )
        throw Error("Invalid song section.");
      return { bar, name };
    });
  }
  let count = 0;
  for (const [p, notes] of Object.entries(tracks)) {
    if (
      !/^[a-z][a-z0-9-]{0,39}$/.test(p) ||
      p === "constructor" ||
      !Array.isArray(notes)
    )
      throw Error("Invalid instrument lane.");
    const sound = instruments?.[p];
    if (sound || !baseParts.includes(p)) {
      if (!Object.hasOwn(library, sound))
        throw Error("Unknown instrument on " + p);
      result.instruments[p] = sound;
    }
    const level = gain?.[p] ?? 1;
    if (!Number.isFinite(level) || level < 0 || level > 5)
      throw Error("Invalid volume on " + p);
    result.gain[p] = level;
    result.tracks[p] = notes.map(([a, d, n, v = 0.85]) => {
      if (
        ++count > 24000 ||
        ![a, d, n].every(Number.isInteger) ||
        a < 0 ||
        a >= 16 * bars ||
        d < 1 ||
        d > 16 * bars ||
        n < 0 ||
        n > 127 ||
        !Number.isFinite(v) ||
        v < 0 ||
        v > 1
      )
        throw Error("Invalid notes on " + p);
      return [a, d, n, v];
    });
  }
  return result;
}
function moveTo(index) {
  if (index < 0 || index >= project.history.length) return;
  project.index = index;
  persist();
  return load({ name: "Song", score: current() });
}
function save(score) {
  const data = clean(score);
  project.history = project.history.slice(0, project.index + 1).slice(-24);
  project.history.push(data);
  return moveTo(project.history.length - 1);
}
function applyPatch(original, patch) {
  const song = structuredClone(original);
  for (const field of ["bpm", "swing", "genre", "key", "bars"])
    if (Object.hasOwn(patch, field)) song[field] = patch[field];
  if (song.bars !== original.bars) {
    delete song.markers;
    if (!Number.isInteger(song.bars) || song.bars < 1 || song.bars > 256)
      throw Error("Invalid bar count.");
    for (const [p, notes] of Object.entries(original.tracks)) {
      song.tracks[p] = [];
      for (
        let offset = 0;
        offset < song.bars * 16;
        offset += original.bars * 16
      ) {
        for (const [a, ...rest] of notes)
          if (a + offset < song.bars * 16)
            song.tracks[p].push([a + offset, ...rest]);
      }
    }
  }
  for (const field of ["tracks", "instruments", "gain"])
    song[field] = { ...song[field], ...patch[field] };
  return clean(song);
}
let initialized = false,
  sourceRevision = 0;
async function syncProject(list) {
  const version = list[0] ? key(list[0]) : "empty";
  if (project.source === version && initialized) return;
  const id = ++sourceRevision;
  try {
    if (project.source !== version && list.length) {
      const items = project.history.length
        ? [list[0]]
        : list.slice(0, 12).reverse();
      const scores = await Promise.all(
        items.map(async (item) =>
          clean(
            await (
              await get("/timeline/" + encodeURIComponent(item.name))
            ).json(),
          ),
        ),
      );
      if (id !== sourceRevision) return;
      project.history = project.history
        .slice(0, project.index + 1)
        .concat(scores)
        .slice(-25);
      project.index = project.history.length - 1;
    }
    initialized = true;
    project.source = version;
    if (!current()) {
      project.history = [blank()];
      project.index = 0;
    }
    moveTo(project.index);
  } catch (e) {
    feedback(e.message);
  }
}
$("#undo").onclick = () => moveTo(project.index - 1);
$("#redo").onclick = () => moveTo(project.index + 1);
$("#newSong").onclick = () => {
  if (current()) save(blank());
};
$("#download").onclick = () => {
  if (!current()) return;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(current(), null, 2)], {
      type: "application/json",
    }),
  );
  a.download = "vibe-dj.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
$("#openSong").onclick = () => $("#file").click();
$("#file").onchange = async (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f) return;
  try {
    save(JSON.parse(await f.text()));
    feedback("Opened " + f.name);
  } catch (error) {
    feedback("Could not open this score. " + error.message);
  }
};
$("#composer").onsubmit = async (e) => {
  e.preventDefault();
  const prompt = $("#direction").value.trim(),
    source = current();
  if (!source || !prompt || $("#compose").disabled) return;
  $("#compose").disabled = true;
  feedback("Composing…");
  try {
    const response = await fetch("/compose", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Vibe-Edit": "1" },
      body: JSON.stringify({ song: source, prompt }),
    });
    const patch = await response.json();
    if (!response.ok) throw Error(patch.error);
    if (current() !== source)
      throw Error("Song changed during this edit. Try again.");
    await save(applyPatch(source, patch));
    feedback(String(patch.summary || "Updated"));
    if ($("#direction").value.trim() === prompt) $("#direction").value = "";
    if (!playing) jump(0, true);
  } catch (error) {
    feedback(error.message);
  } finally {
    $("#compose").disabled = false;
  }
};
get("/account")
  .then((r) => r.json())
  .then(({ connected }) => {
    $("#account").textContent = connected ? "Codex · ChatGPT" : "Codex offline";
    if (!connected)
      feedback("Sign in to the local Codex CLI with ChatGPT to compose.");
  })
  .catch(() => feedback("Local Codex unavailable"));

// Detect a single hummed line on the device. No recording leaves the page.
async function importHum(file) {
  const source = current();
  const decoded = await ctx.decodeAudioData(await file.arrayBuffer());
  const rate = 8000;
  const offline = new OfflineAudioContext(
    1,
    Math.ceil(Math.min(90, decoded.duration) * rate),
    rate,
  );
  const voice = offline.createBufferSource();
  voice.buffer = decoded;
  voice.connect(offline.destination);
  voice.start();
  const data = (await offline.startRendering()).getChannelData(0);
  const frames = [],
    delta = new Float32Array(126);
  for (let i = 0; i + 445 < data.length; i += 160) {
    let energy = 0;
    for (let j = 0; j < 320; j++) energy += data[i + j] ** 2;
    let pitch = 0;
    if (energy > 0.004) {
      let sum = 0;
      for (let lag = 1; lag <= 125; lag++) {
        let diff = 0;
        for (let j = 0; j < 320; j++)
          diff += (data[i + j] - data[i + j + lag]) ** 2;
        sum += diff;
        delta[lag] = sum ? (diff * lag) / sum : 1;
        if (lag >= 10 && delta[lag - 1] < 0.2 && delta[lag] > delta[lag - 1]) {
          const mid = lag - 1;
          const shift =
            (0.5 * (delta[mid - 1] - delta[lag])) /
            (delta[mid - 1] + delta[lag] - 2 * delta[mid]);
          pitch = Math.round(69 + 12 * Math.log2(rate / (mid + shift) / 440));
          break;
        }
      }
    }
    frames.push(pitch);
  }
  const stable = frames.map(
    (_, i) => frames.slice(Math.max(0, i - 2), i + 3).sort((a, b) => a - b)[2],
  );
  const spans = [];
  for (let i = 0, j; i < stable.length; i = j) {
    j = i + 1;
    while (j < stable.length && stable[j] === stable[i]) j++;
    if (stable[i] && j - i >= 4) spans.push([i, j, stable[i]]);
  }
  if (!spans.length) throw Error("No clear notes found. Hum a single melody.");
  const step = source.bpm / 750,
    origin = spans[0][0];
  const center = spans.map((n) => n[2]).sort((a, b) => a - b)[
    Math.floor(spans.length / 2)
  ];
  const hook = [];
  for (const [a, b, pitch] of spans) {
    const start = Math.round((a - origin) * step);
    if (start === hook.at(-1)?.[0]) continue;
    hook.push([
      start,
      Math.max(1, Math.round((b - origin) * step) - start),
      pitch + 12 * Math.round((68 - center) / 12),
      0.9,
    ]);
  }
  const bars =
    source.bars *
    Math.ceil((hook.at(-1)[0] + hook.at(-1)[1]) / (16 * source.bars));
  const hasMusic = Object.values(source.tracks).some((notes) => notes.length);
  const lane = source.tracks.lead.length ? "hum" : "lead";
  const layer = { key: source.key, tracks: { [lane]: hook } };
  if (!hasMusic) {
    const fit = (index) =>
      hook.reduce(
        (total, [, , n]) =>
          total +
          ([
            0,
            2,
            index >= 12 ? 3 : 4,
            5,
            7,
            index >= 12 ? 8 : 9,
            index >= 12 ? 10 : 11,
          ].includes((n - index + 36) % 12)
            ? 1
            : 0) +
          ((n - index) % 12 === 0 ? 0.15 : 0),
        0,
      );
    layer.key = keys.reduce((best, k, i) =>
      fit(i) > fit(keys.indexOf(best)) ? k : best,
    );
  }
  tune(layer, layer.key);
  if (current() !== source) throw Error("Song changed. Try your hum again.");
  save(
    applyPatch(source, {
      bars,
      key: layer.key,
      tracks: layer.tracks,
      instruments: lane === "hum" ? { hum: "Piano C5" } : {},
    }),
  );
  feedback("Added " + hook.length + " notes in " + layer.key);
}
$("#hum").onclick = () => $("#recording").click();
$("#recording").onchange = async (e) => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file || !current()) return;
  try {
    await importHum(file);
  } catch (error) {
    feedback(error.message);
  }
};
