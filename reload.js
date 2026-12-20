// A new worklet gets a unique registration in the existing AudioContext.
async function replaceSynth(version) {
  await ctx.audioWorklet.addModule("/synth.js?v=" + version);
  const node = new AudioWorkletNode(ctx, "live-" + version, {
    numberOfInputs: 0,
    outputChannelCount: [2],
  });
  const old = synth;
  node.port.onmessage = onClock;
  node.onprocessorerror = () => status("Synth error");
  const out = ctx.createGain();
  out.gain.value = 0;
  node.connect(out).connect(ctx.destination);
  const now = ctx.currentTime;
  const previous = old.outputGain;
  if (previous) previous.gain.linearRampToValueAtTime(0, now + 0.015);
  else old.disconnect();
  node.outputGain = out;
  out.gain.linearRampToValueAtTime(1, now + 0.015);
  old.port.onmessage = null;
  synth = node;
  synth.port.postMessage({ type: "bank", sounds });
  mixer();
  if (playing && song) {
    sendScore(song, "play", position());
    if (queued) sendScore(queued, "queue");
  }
  setTimeout(() => {
    old.port.postMessage({ type: "stop" });
    old.disconnect();
    previous?.disconnect();
  }, 80);
}
let assetVersions;
function watchAssets(event) {
  const next = JSON.parse(event.data);
  const prev = assetVersions;
  assetVersions = next;
  if (!prev) return;
  const changed = Object.keys(next).filter(
    (k) => !k.includes(".") && next[k] !== prev[k],
  );
  if (changed.length) {
    Promise.all(
      changed.map(async (name) => {
        const response = await get("/samples/" + name);
        sounds[name] = (
          await ctx.decodeAudioData(await response.arrayBuffer())
        ).getChannelData(0);
      }),
    )
      .then(() => {
        synth.port.postMessage({ type: "bank", sounds });
        if (song) load(queued || song);
      })
      .catch(() => status("Sample update failed"));
  }
  if (
    prev["player.html"] !== next["player.html"] ||
    prev["bank.js"] !== next["bank.js"] ||
    prev["studio.js"] !== next["studio.js"] ||
    prev["reload.js"] !== next["reload.js"]
  ) {
    if ($("#direction").value || $("#compose").disabled) {
      status("Update ready");
      return;
    }
    sessionStorage.setItem(
      "vibe-session",
      JSON.stringify({
        name: song?.name,
        at: position(),
        playing,
        loop,
        mute: [...mute],
        solo: [...solo],
      }),
    );
    location.reload();
  } else if (prev["synth.js"] !== next["synth.js"]) {
    replaceSynth(next["synth.js"]).catch((e) => {
      console.error(e);
      status("Synth update failed");
    });
  }
}
