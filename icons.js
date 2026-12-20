// 24-unit drawings. The optional second path carries solid details.
const iconPaths = {
  undo: ["M8.5 4.5 3 10l5.5 5.5M4 10h10a6.5 6.5 0 0 1 6.5 6.5V19"],
  redo: ["m15.5 4.5 5.5 5.5-5.5 5.5M20 10H10a6.5 6.5 0 0 0-6.5 6.5V19"],
  newSong: [
    "M19.5 9v9.5a3 3 0 0 1-3 3h-9a3 3 0 0 1-3-3v-13a3 3 0 0 1 3-3H13q1 0 2 1l3.5 3.5q1 1 1 2ZM13 3v3.5a2 2 0 0 0 2 2h4M9 14h6m-3-3v6",
  ],
  openSong: [
    "M3 18V7a3 3 0 0 1 3-3h3q1 0 2 1l1.5 1.5H18a2.5 2.5 0 0 1 2.5 2.5M3 18l2-6q.4-1.4 2-1.4h13q2 0 1.5 2l-1.7 5.6q-.5 1.8-2.6 1.8H5q-2 0-2-2Z",
  ],
  download: [
    "M6 3h9q1.3 0 2.2.9l2.9 2.9Q21 7.7 21 9v9a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3ZM8 3v4a1.5 1.5 0 0 0 1.5 1.5h4A1.5 1.5 0 0 0 15 7V3M7 21v-5.5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2V21",
  ],
  wav: ["M3 14v3a3 3 0 0 0 3 3h12a3 3 0 0 0 3-3v-3M12 3v12m-5-5 5 5 5-5"],
  hum: [
    "M9 5.5a3 3 0 0 1 6 0V11a3 3 0 0 1-6 0ZM5 10.5v.5a7 7 0 0 0 14 0v-.5M12 18v3.5",
  ],
  compose: ["M12 20V4.5M5 11l5.9-5.9q1.1-1.1 2.2 0L19 11"],
  play: [
    null,
    "M5.5 5.1q0-3.1 2.8-1.6l12 6.8q2.6 1.7 0 3.4l-12 6.8q-2.8 1.5-2.8-1.6Z",
  ],
  pause: [
    null,
    "M5 5.5a2.5 2.5 0 0 1 5 0v13a2.5 2.5 0 0 1-5 0Zm9 0a2.5 2.5 0 0 1 5 0v13a2.5 2.5 0 0 1-5 0Z",
  ],
  reset: [
    null,
    "M3.5 5.5a1.7 1.7 0 0 1 3.4 0v13a1.7 1.7 0 0 1-3.4 0ZM21 5.8q0-3-2.6-1.4L9 10.5q-2.2 1.5 0 3l9.4 6.1Q21 21.2 21 18.2Z",
  ],
  loop: [
    "M3 11a5 5 0 0 1 5-5h12m-3.5-3.5L20 6l-3.5 3.5M21 13a5 5 0 0 1-5 5H4m3.5 3.5L4 18l3.5-3.5",
  ],
  arrange: [
    null,
    "M2 6q0-2 2-2h6q2 0 2 2t-2 2H4Q2 8 2 6Zm13 0q0-2 2-2h3q2 0 2 2t-2 2h-3q-2 0-2-2ZM6 12q0-2 2-2h10q2 0 2 2t-2 2H8q-2 0-2-2ZM2 18q0-2 2-2h2q2 0 2 2t-2 2H4q-2 0-2-2Zm9 0q0-2 2-2h7q2 0 2 2t-2 2h-7q-2 0-2-2Z",
  ],
  groove: [
    null,
    Array.from({ length: 12 }, (_, i) => {
      const x = 4.5 + (i % 4) * 5,
        y = 6 + Math.floor(i / 4) * 6;
      return [0, 2, 5, 7, 8, 11].includes(i)
        ? `M${x - 2} ${y - 1}q0-1 1-1h2q1 0 1 1v2q0 1-1 1h-2q-1 0-1-1Z`
        : `M${x - 1.15} ${y}a1.15 1.15 0 1 0 2.3 0 1.15 1.15 0 1 0-2.3 0`;
    }).join(""),
  ],
  browse: ["M3 10v4M7.5 6v12M12 3v18m4.5-13v8M21 10v4"],
  kick: [
    "M4 10.5a8 8 0 1 0 16 0 8 8 0 1 0-16 0M6 16l-4 4m16-4 4 4M10 10l5 10m-3 1h6",
    "M7 10a2.6 2.6 0 1 0 5.2 0 2.6 2.6 0 1 0-5.2 0",
  ],
  drum: [
    "M3 8a9 3.5 0 1 0 18 0 9 3.5 0 1 0-18 0Zm0 0v8c0 5 18 5 18 0V8M8 12v7m8-7v7",
  ],
  clap: [
    "M8 14 3 7.5a1.8 1.8 0 0 1 3-2L10 11 6.5 5a1.8 1.8 0 0 1 3.1-1.8L13 9l-1-2a1.8 1.8 0 0 1 3.2-1.6l3.4 7.2c3.5 7.8-6 12-11.4 6.8l-4.3-4.6a1.8 1.8 0 0 1 2.5-2.6L8 14ZM20.5 3l-2 2",
  ],
  hats: ["M3 10q9-8 18 0ZM3 14q9 3 18 0M12 3v3m0 10v5m-3 0 3-2 3 2"],
  bass: [
    "M5 10C3 2 16 1 16 9c0 5-5 9-12 11",
    "M3.7 10a2.65 2.65 0 1 0 5.3 0 2.65 2.65 0 1 0-5.3 0M18.5 7a1.5 1.5 0 1 0 3 0 1.5 1.5 0 1 0-3 0m0 6a1.5 1.5 0 1 0 3 0 1.5 1.5 0 1 0-3 0",
  ],
  keys: [
    "M5.5 5h13a3 3 0 0 1 3 3v8a3 3 0 0 1-3 3h-13a3 3 0 0 1-3-3V8a3 3 0 0 1 3-3ZM9 11v8m6-8v8",
    "M7 5v6a2 2 0 0 0 4 0V5Zm6 0v6a2 2 0 0 0 4 0V5Z",
  ],
  lead: [
    "M8.5 18V7q0-1.3 1.4-1.6l9-1.9q1.6-.3 1.6 1.3v10.7",
    "M8.5 7l12-2.6v2.8l-12 2.6ZM2 18.7c0-4.3 7.5-5.5 7.5-1.2S2 23 2 18.7Zm12-2.5c0-4.3 7.5-5.5 7.5-1.2S14 20.5 14 16.2Z",
  ],
  guitar: [
    "M14.6 8.4C12.3 6 9 6.6 8 9.3c-.6 1.5-2.2 1-3.8 2.6-4.5 4.5 3.4 12.4 7.9 7.9 1.6-1.6 1.1-3.2 2.6-3.8 2.7-1 3.3-4.3.9-6.6ZM11 13 21 3m-2 0 2 2M6.5 15.5l2 2",
    "M9 13a2 2 0 1 0 4 0 2 2 0 1 0-4 0",
  ],
  strings: [
    "M7 6C4 6 3 9 5 11q2 1.5-1 3C.5 17 3 21 9 21s8.5-4 5-7q-3-1.5-1-3c2-2 1-5-2-5M9 2v14M21 3l-1 17",
  ],
  brass: [
    "M2 9h11q3 0 6.5-3.5Q21 4 21 6v11q0 2-1.5.5Q16 14 13 14H7a2.5 2.5 0 0 1 0-5M8 6v5m4-5v5M2 8v2",
  ],
  flute: [
    "m3 17 14-14q1-1 2 0l2 2q1 1 0 2L7 21q-1 1-2 0l-2-2q-1-1 0-2ZM6 14l4 4m6-14 4 4m-9 5h.1m2.9-3h.1",
  ],
  mallet: [
    "M5 5l10 11M19 5 9 16M4 19h16",
    "M2 5a3 3 0 1 0 6 0 3 3 0 1 0-6 0m14 0a3 3 0 1 0 6 0 3 3 0 1 0-6 0",
  ],
  pad: ["M2 10q5-6 10 0t10 0M2 15q5-6 10 0t10 0"],
  shaker: [
    "M3 5l1.5 2M19 18l1.5 2M10 14C4 8 15-1 20 4s-4 16-10 10ZM9 13l-5.5 5.1a1.8 1.8 0 0 0 2.5 2.5l5-5.6M10 6l8 8",
  ],
  synth: [
    "M2 17v-8q0-2 2-2h2.7q2 0 2 2v6q0 2 2 2h2.6q2 0 2-2V9q0-2 2-2H20q2 0 2 2v8",
  ],
  search: ["M3 10.5a7.5 7.5 0 1 0 15 0 7.5 7.5 0 1 0-15 0M16 16l5 5"],
  layer: [
    "m3 8 8-4q1-.5 2 0l8 4-8 4q-1 .5-2 0ZM3 12.5l8 4q1 .5 2 0M3 17l8 4q1 .5 2 0M18.5 13v8m-4-4h8",
  ],
  close: ["M5.5 5.5l13 13m0-13-13 13"],
};

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  iconPaths[name].forEach((d, solid) => {
    if (!d) return;
    const path = document.createElementNS(svg.namespaceURI, "path");
    path.setAttribute("d", d);
    path.setAttribute("fill", solid ? "currentColor" : "none");
    if (!solid) {
      path.setAttribute("stroke", "currentColor");
      path.setAttribute("stroke-width", name === "synth" || name === "strings" ? "2.1" : "1.9");
      path.setAttribute("stroke-linejoin", "round");
      path.setAttribute("stroke-linecap", "round");
    }
    if (name === "arrange")
      path.setAttribute("transform", "translate(0 1.2) scale(1 .9)");
    svg.append(path);
  });
  return svg;
}
for (const control of document.querySelectorAll("[data-icon]"))
  control.prepend(icon(control.dataset.icon));

function soundIcon(name, drum = false) {
  for (const [pattern, id] of [
    [/kick/i, "kick"],
    [/hat|ride|cymbal|crash|closed|open/i, "hats"],
    [/shaker|maraca|cabasa|tambourine/i, "shaker"],
    [/clap/i, "clap"],
    [/snare|rim|tom|conga|bongo|timbale/i, "drum"],
    [/bassoon|bass clarinet/i, "flute"],
    [/bass|sub/i, "bass"],
    [
      /piano|keys|organ|harpsichord|clavinet|grand|tines|celeste|harmonium/i,
      "keys",
    ],
    [/guitar|banjo/i, "guitar"],
    [/string|violin|viola|cello|harp|fiddle/i, "strings"],
    [/horn|brass|trombone|trumpet|tuba/i, "brass"],
    [/flute|oboe|clarinet|piccolo|sax/i, "flute"],
    [
      /bell|marimba|xylophone|mallet|vibra|chime|kalimba|glockenspiel|balafon/i,
      "mallet",
    ],
    [/pad|choir/i, "pad"],
    [/synth|pulse|saw|square/i, "synth"],
  ])
    if (pattern.test(name)) return id;
  return drum ? "drum" : "lead";
}
