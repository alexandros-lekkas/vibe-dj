// Production controls operate on a copy. Save once so a single undo restores the loop.
for (const dialog of document.querySelectorAll("dialog"))
  dialog.querySelector(".dialog-title button").onclick = () => dialog.close();
$("#groove").onclick = () => {
  if (!current()) return;
  const data = structuredClone(current());
  const groove = grooves[data.genre];
  data.bpm = groove.bpm;
  data.swing = groove.swing;
  for (const [lane, pitch] of [
    ["kick", 36],
    ["clap", 39],
    ["hats", 42],
  ]) {
    delete data.instruments[lane];
    data.tracks[lane] = [];
    for (let bar = 0; bar < data.bars; bar++)
      [...groove[lane]].forEach((hit, i) => {
        if (hit !== ".")
          data.tracks[lane].push([
            16 * bar + i,
            1,
            hit === "O" ? 46 : pitch,
            hit === "x" ? 0.38 : lane === "kick" ? 1 : 0.82,
          ]);
      });
  }
  try {
    save(data);
    feedback(data.genre + " drums · " + data.bpm + " BPM");
  } catch (e) {
    feedback(e.message);
  }
};
$("#arrange").onclick = () => {
  if (!current()) return;
  $("#forms").showModal();
};
for (const [style, description] of Object.entries({
  Pop: "Verse · Chorus · Bridge",
  Club: "Build · Drop · Break",
  Short: "One-minute edit",
})) {
  const button = document.createElement("button");
  const detail = document.createElement("span");
  detail.textContent = description;
  button.append(style, detail);
  button.onclick = () => {
    $("#forms").close();
    try {
      const data = arrangeSong(current(), style, grooves[current().genre]);
      save(data);
      feedback(
        style +
          " · " +
          data.bars +
          " bars · " +
          clock((data.bars * 240) / data.bpm),
      );
    } catch (e) {
      feedback(e.message);
    }
  };
  $("#formsList").append(button);
}
function showSections(s) {
  const row = $("#sections");
  row.replaceChildren();
  s?.markers?.forEach(({ bar, name }, i) => {
    const b = document.createElement("button");
    b.textContent = name;
    b.title = name + " · Bar " + (bar + 1);
    b.style.flex = (s.markers[i + 1]?.bar ?? s.bars) - bar + " 1 0";
    b.onclick = () => jump((bar * s.length) / s.bars);
    row.append(b);
  });
}
$("#wav").onclick = async () => {
  if (!current()) return;
  $("#wav").disabled = true;
  feedback("Exporting WAV…");
  try {
    await downloadMix(current());
    feedback("Stereo WAV ready");
  } catch (e) {
    feedback(e.message);
  } finally {
    $("#wav").disabled = false;
  }
};

let selection,
  previewVoice,
  auditionId = 0;
function stopAudition() {
  auditionId++;
  previewVoice?.stop();
  previewVoice = null;
}
async function audition(name) {
  stopAudition();
  const id = auditionId;
  const [slug, , level] = library[name];
  await ctx.resume();
  const pcm = await sample(slug);
  if (id !== auditionId) return;
  const buffer = ctx.createBuffer(1, pcm.length, ctx.sampleRate);
  buffer.copyToChannel(pcm, 0);
  const source = ctx.createBufferSource(),
    volume = ctx.createGain();
  source.buffer = buffer;
  volume.gain.value = Math.min(0.65, level);
  const end = ctx.currentTime + Math.min(2.5, buffer.duration);
  volume.gain.setValueAtTime(
    volume.gain.value,
    Math.max(ctx.currentTime, end - 0.1),
  );
  volume.gain.linearRampToValueAtTime(0, end);
  source.connect(volume).connect(ctx.destination);
  source.start();
  source.stop(end);
  previewVoice = source;
}
function showSounds() {
  const query = $("#query").value.toLowerCase().trim();
  const list = $("#results");
  list.replaceChildren();
  selection = null;
  $("#apply").disabled = $("#layer").disabled = true;
  for (const [name, [, root]] of Object.entries(library)) {
    if (!name.toLowerCase().includes(query)) continue;
    const b = document.createElement("button");
    b.append(icon(soundIcon(name, !root)), name, icon("play"));
    b.setAttribute("aria-pressed", false);
    b.onclick = () => {
      list
        .querySelector("[aria-pressed=true]")
        ?.setAttribute("aria-pressed", false);
      b.setAttribute("aria-pressed", true);
      selection = name;
      $("#apply").disabled = $("#layer").disabled = false;
      audition(name).catch(() => {
        b.title = "Sample unavailable";
        b.lastChild.replaceWith("Unavailable");
      });
    };
    list.append(b);
  }
  if (!list.childElementCount) list.textContent = "No matching sounds";
  list.scrollTop = 0;
}
$("#browse").onclick = () => {
  if (!current()) return;
  $("#target").replaceChildren(
    ...Object.keys(current().tracks).map(
      (p) => new Option(p.replaceAll("-", " "), p),
    ),
  );
  $("#target").value =
    Object.keys(current().tracks).find((p) => expanded.has(p)) || "lead";
  $("#query").value = "";
  $("#query").placeholder = "Search " + Object.keys(library).length + " sounds";
  showSounds();
  $("#picker").showModal();
  $("#query").focus();
};
$("#query").oninput = showSounds;
$("#picker").onclose = stopAudition;
function assignSelection(layer) {
  const data = structuredClone(current());
  const p = $("#target").value;
  $("#picker").close();
  if (!selection || !data.tracks[p]) return;
  let lane = p;
  if (layer) {
    if (!data.tracks[p].length)
      return feedback("Pick a track with notes to layer.");
    const slug = selection
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .slice(0, 30);
    lane = "add-" + slug;
    let i = 1;
    while (Object.hasOwn(data.tracks, lane)) lane = "add-" + slug + "-" + ++i;
    data.tracks[lane] = data.tracks[p];
    data.gain[lane] = 0.52;
  }
  data.instruments[lane] = selection;
  try {
    save(data);
    feedback(selection + " · " + lane.replaceAll("-", " "));
  } catch (e) {
    feedback(e.message);
  }
}
$("#apply").onclick = () => assignSelection(false);
$("#layer").onclick = () => assignSelection(true);
