"""Check that the two sides of every break fit in the exported hull mesh."""
import gzip
from pathlib import Path
import struct

import numpy as np


def read_int(stream):
    return struct.unpack("<i", stream.read(4))[0]


def check_pair(left, right, axis, minimum_span):
    # The neighbouring solid must contain identical triangles with reverse winding.
    np.testing.assert_allclose(left, right[:, [0, 2, 1]], rtol=0, atol=3e-5)
    assert np.ptp(left[:, :, axis]) > minimum_span, "Fracture is too flat"


def read_cuts(path):
    transverse = {}
    longitudinal = {}
    with gzip.open(path, "rb") as stream:
        assert stream.read(4) == b"CWN2"
        stream.read(3 * read_int(stream))
        for _ in range(read_int(stream)):
            name = stream.read(read_int(stream)).decode()
            pivot = np.frombuffer(stream.read(12), dtype="<f4")
            for _ in range(read_int(stream)):
                swatch = read_int(stream)
                count = read_int(stream)
                vectors = 6 if stream.read(1)[0] else 4
                raw = stream.read(count * vectors * 12)
                if swatch not in (23, 24):
                    continue
                _, side, section = name.split()
                section = int(section)
                faces = np.frombuffer(raw, dtype="<f4").reshape(count, vectors, 3)
                positions = faces[:, 1:4].astype(float) + pivot
                if swatch == 24:
                    longitudinal[side, section] = positions
                else:
                    forward = faces[:, 0, 2] > 0
                    transverse[side, section, True] = positions[forward]
                    transverse[side, section, False] = positions[~forward]
        assert not stream.read(1)
    return transverse, longitudinal


if __name__ == "__main__":
    asset = Path(__file__).resolve().parents[1] / "assets" / "atlant.mesh.gz"
    transverse, longitudinal = read_cuts(asset)
    for side in ("port", "starboard"):
        for section in range(11):
            check_pair(transverse[side, section, True],
                       transverse[side, section + 1, False], axis=2, minimum_span=1)
    for section in range(12):
        check_pair(longitudinal["port", section], longitudinal["starboard", section],
                   axis=0, minimum_span=0.8)
    print("All 22 transverse and 12 longitudinal pairs fit and are non-planar.")
