"""Install the credited one-shots in the local, ignored sample cache."""

import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import numpy as np

from percussion import install_percussion
from voices import synthesize

DEST = Path(__file__).parent / "samples"


def sources():
    paths = {}
    for prefix, model, hits in [
        (
            "909",
            "TR-909/Detroit",
            [
                "kick",
                "clap-1",
                "hihat-closed",
                "hihat-open-1",
                "ride",
                "rim",
                "snare",
                "tom-l",
            ],
        ),
        (
            "linn",
            "LM-2",
            [
                "kick",
                "clap",
                "hihat-closed",
                "hihat-open",
                "cabasa",
                "tamb",
                "cowb",
                "conga-m",
                "stick-h",
                "snare-m",
                "crash",
                "tom-h",
            ],
        ),
    ]:
        for key, sound in zip(
            ["kick", "clap", "closed", "open", *hits[4:]], hits, strict=True
        ):
            paths[prefix + "-" + key] = (
                "oramics/sampled/master/DM/" + model + "/samples/" + sound + ".wav"
            )
    for inst, note in [
        ("bass-electric", "E2"),
        ("bass-electric", "As1"),
        ("piano", "C4"),
        ("piano", "C5"),
        ("guitar-nylon", "A3"),
        ("contrabass", "A2"),
        ("xylophone", "C5"),
        *(
            (i, "C4")
            for i in [
                "organ",
                "guitar-electric",
                "guitar-acoustic",
                "flute",
                "violin",
                "saxophone",
                "french-horn",
                "cello",
                "trumpet",
                "bassoon",
                "trombone",
                "harmonium",
            ]
        ),
    ]:
        paths[inst + "-" + note] = (
            "nbrosowsky/tonejs-instruments/master/samples/" + inst + "/" + note + ".mp3"
        )
    for slug, sample in json.loads(
        DEST.with_name("orchestra.json").read_text()
    ).items():
        paths[slug] = (
            "sgossner/VSCO-2-CE/440300901dfe9275fd84e0b7763af1f8443ae62e/"
            + quote(sample)
        )
    return paths


def encode(clip, out):
    """Level-match sustained sounds and retain transient dynamics on short hits."""
    peak = np.max(np.abs(clip))
    if not np.isfinite(peak) or peak <= 1e-6:
        raise ValueError(f"Empty or invalid sample: {out.name}")
    blocks = np.array_split(clip, max(1, len(clip) // 4410))
    loudest = max(np.mean(block**2) ** 0.5 for block in blocks)
    clip = clip * min(0.88 / peak, 0.36 / loudest)
    fade = min(len(clip), 4410)
    clip[-fade:] *= np.linspace(1, 0, fade)
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "s16le",
            "-ar",
            "44100",
            "-ac",
            "1",
            "-i",
            "-",
            out,
        ],
        input=(clip * 32767).astype("<i2").tobytes(),
        check=True,
    )


def fetch(pair):
    name, path = pair
    target = DEST / (name + ".flac")
    if target.is_file():
        return
    with tempfile.TemporaryDirectory(dir=DEST) as tmp:
        source = Path(tmp) / "source"
        out = Path(tmp) / target.name
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "2",
                "https://raw.githubusercontent.com/" + path,
                "-o",
                source,
            ],
            check=True,
        )
        if name.startswith("vsco-"):
            raw = subprocess.check_output(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-i",
                    source,
                    "-af",
                    "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.002",
                    "-ac",
                    "1",
                    "-ar",
                    "44100",
                    "-t",
                    "4",
                    "-f",
                    "f32le",
                    "-",
                ]
            )
            encode(np.frombuffer(raw, dtype="<f4"), out)
            out.replace(target)
            return
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-i",
                source,
                "-af",
                "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.001",
                "-ac",
                "1",
                "-ar",
                "44100",
                "-t",
                "2.5",
                out,
            ],
            check=True,
        )
        out.replace(target)


def install_voice(patch):
    slug, root, _ = patch
    target = DEST / (slug + ".flac")
    if target.is_file():
        return
    with tempfile.TemporaryDirectory(dir=DEST) as tmp:
        out = Path(tmp) / target.name
        encode(synthesize(slug, root), out)
        out.replace(target)


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    install_percussion(DEST)
    library = json.loads(DEST.with_name("library.json").read_text())
    with ThreadPoolExecutor(6) as ex:
        list(
            ex.map(
                install_voice, (v for v in library.values() if v[0].startswith("wave-"))
            )
        )
        list(ex.map(fetch, sources().items()))
