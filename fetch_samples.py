"""Install the credited one-shots in the local, ignored sample cache."""

import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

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
    return paths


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


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(fetch, sources().items()))
