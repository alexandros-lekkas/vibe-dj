// Render through the live instrument engine in a separate audio context. The
// monitor's playback position, loop setting and mute/solo switches stay local.
async function downloadMix(score) {
  const bank = await ensureSamples(score);
  const compiled = compile(score);
  if (!compiled.notes.length) throw Error("Add notes before exporting audio.");

  // Give the last cymbal, chord or delay time to ring out past the final bar.
  const frames = compiled.notes.reduce(
    (end, note) => Math.max(end, note.start + note.end),
    compiled.length,
  );
  const offline = new OfflineAudioContext(2, frames, ctx.sampleRate);
  await offline.audioWorklet.addModule("/synth.js");
  const node = new AudioWorkletNode(offline, "live-synth", {
    numberOfInputs: 0,
    outputChannelCount: [2],
  });
  node.connect(offline.destination);
  let timer;
  let audio;
  try {
    // The worklet acknowledges installation. Starting the fast offline clock
    // before that message can race sample loading and leave a silent first beat.
    audio = await new Promise((resolve, reject) => {
      timer = setTimeout(() => reject(Error("Audio export timed out.")), 15000);
      node.onprocessorerror = () => reject(Error("Audio export failed."));
      node.port.onmessage = ({ data }) => {
        if (data.origin !== 0) return;
        clearTimeout(timer);
        offline.startRendering().then(resolve, reject);
      };
      node.port.postMessage({ type: "bank", sounds: bank });
      node.port.postMessage({
        ...compiled,
        length: frames,
        type: "play",
        at: 0,
        loop: false,
      });
    });
  } finally {
    clearTimeout(timer);
    node.disconnect();
    node.port.close();
  }
  const link = document.createElement("a");
  link.href = URL.createObjectURL(stereoWav(audio));
  link.download = "vibe-dj.wav";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}

function stereoWav(audio) {
  const bytes = audio.length * 4;
  const wav = new DataView(new ArrayBuffer(44 + bytes));
  const tag = (offset, name) => {
    for (let i = 0; i < name.length; i++)
      wav.setUint8(offset + i, name.charCodeAt(i));
  };
  tag(0, "RIFF");
  wav.setUint32(4, 36 + bytes, true);
  tag(8, "WAVEfmt ");
  wav.setUint32(16, 16, true);
  wav.setUint16(20, 1, true); // Linear PCM
  wav.setUint16(22, 2, true);
  wav.setUint32(24, audio.sampleRate, true);
  wav.setUint32(28, audio.sampleRate * 4, true);
  wav.setUint16(32, 4, true);
  wav.setUint16(34, 16, true);
  tag(36, "data");
  wav.setUint32(40, bytes, true);
  for (let channel = 0; channel < 2; channel++) {
    const samples = audio.getChannelData(channel);
    for (let i = 0; i < samples.length; i++) {
      const x = Math.max(-1, Math.min(1, samples[i]));
      wav.setInt16(44 + 4 * i + 2 * channel, Math.round(x * 32767), true);
    }
  }
  return new Blob([wav], { type: "audio/wav" });
}
