import numpy as np

from fetch_samples import sources
from music import LIBRARY
from voices import RATE, synthesize


def test_recording_manifest():
    recorded = {
        slug for slug, _, _ in LIBRARY.values() if not slug.startswith(("wave-", "vd-"))
    }
    assert recorded == set(sources())


def test_pitched_presets():
    fingerprints = set()
    for slug, root, gain in LIBRARY.values():
        if not slug.startswith("wave-"):
            continue
        wave = synthesize(slug, root)
        assert 0 < gain <= 1 and 0 < root < 128
        assert len(wave) >= RATE and np.isfinite(wave).all()
        assert wave[0] == 0 and np.max(np.abs(wave[:RATE])) > 0.01
        fingerprint = wave[:RATE:100].astype("f4").tobytes()
        assert fingerprint not in fingerprints
        fingerprints.add(fingerprint)
    assert fingerprints
