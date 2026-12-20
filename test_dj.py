import json
import os
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np
import pytest
from scipy.io import wavfile

from dj import detect
from engine import SR
from sequence import PARTS, events


def test_hum(tmp_path):
    t = np.arange(22050) / 44100
    pitches = [57, 60, 64, 62]

    def hum(n):
        phase = 2 * np.pi * 440 * 2 ** ((n - 69) / 12) * t + 0.13 * np.sin(
            2 * np.pi * 5 * t
        )
        return (0.5 * np.sin(phase) + 0.2 * np.sin(2 * phase)) * np.clip(
            np.minimum(t, 0.42 - t) * 45, 0, 1
        )

    source = tmp_path / "input.wav"
    wavfile.write(source, SR, np.concatenate([hum(n) for n in pitches]).astype("f4"))
    mp3 = tmp_path / "hum.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-i", source, mp3], check=True)
    out = tmp_path / "take"
    subprocess.run(
        [sys.executable, "dj.py", "hum", mp3, out, "--bpm", "120"], check=True
    )
    song = json.loads((out / "song.json").read_text())
    live = tmp_path / "live"
    subprocess.run(
        [sys.executable, "dj.py", "hum", mp3, live, "--bpm", "120", "--live"],
        check=True,
    )
    assert list(live.iterdir()) == [live / "song.json"]
    assert json.loads((live / "song.json").read_text()) == song
    assert [n for _, _, n in song["melody"]] == pitches
    assert [a for a, _, _ in song["melody"]] == [0, 4, 8, 12]
    assert len(mido.MidiFile(out / "song.mid").tracks) == 7
    rate, mix = wavfile.read(out / "mix.wav")
    assert rate == SR and mix.shape == (round(9.6 * SR), 2)
    assert 0.8 < np.abs(mix).max() / 32767 < 0.95
    stems = [wavfile.read(out / f"{part}.wav")[1] for part in PARTS]
    assert all(np.any(stem) for stem in stems)
    np.testing.assert_allclose(sum(stems), mix / 32767, atol=0.00002)
    assert (out / "mix.mp3").stat().st_size > 10000
    song["patterns"]["kick"] = "X............x.."
    assert [a for a, _, _, _ in events(song, "kick")] == [16, 29, 32, 45]


def test_silence(tmp_path):
    path = tmp_path / "silent.wav"
    wavfile.write(path, SR, np.zeros(SR, dtype="f4"))
    with pytest.raises(ValueError, match="No stable"):
        detect(path)


def test_preview_catalog(tmp_path, monkeypatch):
    import preview

    monkeypatch.setattr(preview, "TAKES", tmp_path)
    assert preview.catalog() == []
    take = tmp_path / "draft"
    take.mkdir()
    score = take / "song.json"
    score.write_text('{"bpm": 116}')
    assert preview.catalog() == []
    song = json.loads(preview.ROOT.joinpath("demo.json").read_text())
    score.write_text(json.dumps(song))
    (tmp_path / "alias").symlink_to(take, target_is_directory=True)
    first = preview.catalog()
    assert [s["name"] for s in first] == ["draft"]
    assert preview.timeline(score, int(first[0]["version"]))["tracks"]["lead"]
    song["sections"] = [["keys"]]
    song["bpm"] = 96
    score.write_text(json.dumps(song))
    timestamp = int(first[0]["version"]) + 1000000000
    os.utime(score, ns=(timestamp, timestamp))
    updated = preview.catalog()
    assert updated[0]["bpm"] == 96
    assert updated[0]["version"] != first[0]["version"]
    assert preview.timeline(score, timestamp)["tracks"]["lead"] == []
    score.rename(take / "old.json")
    assert preview.catalog() == []


def test_layer_and_key(tmp_path):
    from music import choose_key, expand, snap
    from preview import timeline

    score = json.loads((Path(__file__).parent / "demo.json").read_text())
    score.update(
        instruments={"rim": "909 Rim"},
        lanes={"rim": [[1, 1, 37, 0.8]]},
        bassline=[[0, 3, 36]],
    )
    larger = expand(score, 7)
    assert larger["bars"] == 8 and larger["lanes"]["rim"][1][0] == 65
    assert score["bars"] == 4
    path = tmp_path / "song.json"
    path.write_text(json.dumps(larger))
    result = timeline(path, 1)
    assert len(result["tracks"]) == 7
    assert result["tracks"]["rim"][2][0] == 129
    assert choose_key([[0, 4, 59], [4, 4, 62], [8, 4, 66], [12, 4, 59]]) == "B minor"
    assert snap([[0, 3, 65]], "B minor") == [[0, 3, 64]]
