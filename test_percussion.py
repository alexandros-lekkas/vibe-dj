import hashlib
import json

import numpy as np

from music import KITS, LIBRARY, ROOT
from percussion import RATE, hit, names


def test_genre_banks_and_rhythms():
    grooves = json.loads((ROOT / "grooves.json").read_text())
    assert grooves.keys() == KITS.keys()
    library = {name: root for name, root, _ in LIBRARY.values()}
    for genre, patches in KITS.items():
        assert len(patches) == 7
        for i, (name, root, level) in enumerate(patches):
            assert library[name] == root
            assert (root == 0) == (i < 4)
            assert level > 0
        groove = grooves[genre]
        assert 20 <= groove["bpm"] <= 400
        assert 0 <= groove["swing"] < 1
        for lane in ("kick", "clap", "hats"):
            pattern = groove[lane]
            assert len(pattern) == 16
            assert set(pattern) <= set(".xXO" if lane == "hats" else ".xX")
            assert pattern.strip(".")


def test_original_hits_are_distinct_and_have_headroom():
    library = {
        slug[3:]
        for slug, root, _ in LIBRARY.values()
        if slug.startswith("vd-") and root == 0
    }
    assert library == set(names())
    fingerprints = set()
    for slug in library:
        sound = hit(slug)
        assert 0 < len(sound) <= RATE * 3
        assert 0.01 < np.abs(sound).max() < 1
        assert sound[0] == sound[-1] == 0
        fingerprints.add(hashlib.sha256(sound.astype("<f4")).digest())
    assert len(fingerprints) == len(library)
