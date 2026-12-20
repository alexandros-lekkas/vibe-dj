# Sound sources

Run `uv run fetch_samples.py` with FFmpeg and curl available. The installer creates a local cache of mono, 44.1 kHz FLAC files in `samples/`. Existing files are reused. No recordings are committed.

## Studio instruments

- The 56 `wave-` presets in `voices.py` use original synthesis. They combine additive oscillators, frequency modulation, detuned unison, drawbars, struck resonances and envelopes. The 64 `vd-` percussion sounds in `percussion.py` are synthesized locally as well. Neither bank uses third-party recordings.
- The 53 `vsco-` sounds are individual notes and articulations from [Versilian Studios Chamber Orchestra 2, Community Edition](https://github.com/sgossner/VSCO-2-CE/tree/440300901dfe9275fd84e0b7763af1f8443ae62e), released under [CC0 1.0 Universal](https://github.com/sgossner/VSCO-2-CE/blob/440300901dfe9275fd84e0b7763af1f8443ae62e/LICENSE). Recorded by Sam Gossner of Versilian Studios and Simon Dalzell of Ivy Audio. Sample cutting by Elan Hickler of Soundemote. See the [project homepage](https://vis.versilstudios.com/vsco-community.html) and [source file list](../orchestra.json). The installer trims leading silence, downmixes, limits each clip to four seconds, adjusts levels and fades the tail.

Each pitched preset has a single reference note. Playback transposes it to the requested MIDI pitch by changing speed. The timbre and maximum sustain therefore change across registers. A short articulation such as pizzicato will decay even on a held note.

## Earlier recordings

The original 39 patches remain available for existing projects. Their source URLs are listed in [fetch_samples.py](../fetch_samples.py). These recordings are trimmed and converted locally.

- [Tone.js Instruments](https://github.com/nbrosowsky/tonejs-instruments) by nbrosowsky provides the earlier 19 pitched samples under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Include credit and identify modifications when using those recordings.
- Oramics Sampled identifies the 12 [Linn LM-2 samples](https://github.com/oramics/sampled/tree/master/DM/LM-2) as public domain. Its listing for the eight [TR-909 Detroit samples](https://github.com/oramics/sampled/tree/master/DM/TR-909/Detroit) gives no license. Check the upstream terms before release or replace those patches with locally synthesized percussion.
