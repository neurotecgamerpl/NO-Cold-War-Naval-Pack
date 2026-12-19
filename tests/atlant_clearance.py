"""Offline overlap test for the stowed P-500 render meshes and Atlant scenery."""
from pathlib import Path
import gzip
import struct
import numpy as np


def mesh(name):
    assets = Path(__file__).resolve().parents[1] / "assets"
    with gzip.open(assets / f"{name}.mesh.gz", "rb") as stream:
        def count():
            return struct.unpack("<i", stream.read(4))[0]

        assert stream.read(4) == b"CWN2"
        stream.read(count() * 3)
        for _ in range(count()):
            key = stream.read(count()).decode()
            pivot = np.frombuffer(stream.read(12), "<f4").astype(float)
            for _ in range(count()):
                swatch = count()
                n = count()
                size = 6 if stream.read(1)[0] else 4
                block = np.frombuffer(stream.read(n*size*12), "<f4")
                if swatch in (23, 24) or key.startswith(("Plate collider ", "Load ")):
                    continue
                yield key, pivot, block.reshape(n, size, 3)[:, 1:4] + pivot
        assert not stream.read(1)


def distances(polygons):
    # Minimum projected distance to a polygon, including a face spanning the origin.
    side = np.roll(polygons, -1, axis=1) - polygons
    denom = np.maximum(1e-16, np.sum(side*side, axis=2))
    t = (-np.sum(polygons*side, axis=2) / denom).clip(0, 1)
    closest = polygons + t[:, :, None]*side
    r = np.linalg.norm(closest, axis=2).min(1)
    cross = polygons[:, :, 0]*side[:, :, 1] - polygons[:, :, 1]*side[:, :, 0]
    inside = (np.min(cross, 1) > 1e-10) | (np.max(cross, 1) < -1e-10)
    return np.where(inside, 0., r)


def cut(polygon, z, sign):
    result = []
    for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
        if sign*(a[2]-z) >= 0:
            result.append(a)
        if (a[2]-z)*(b[2]-z) < 0:
            result.append(a + (b-a)*((z-a[2])/(b[2]-a[2])))
    return np.asarray(result)


def check():
    radius = 1.035
    back = 0.
    front = 0.
    for name, _, triangles in mesh("bazalt"):
        scale = .51 if name == "P-500 display fins" else 1.
        assert np.linalg.norm(triangles[:, :, :2], axis=2).max()*scale < radius
        back = min(back, triangles[:, :, 2].min()-6.07)
        front = max(front, triangles[:, :, 2].max()-6.07+12.4)
    assert back < -11 and front > 11
    data = list(mesh("atlant"))
    vertices = np.concatenate([t for _, _, t in data])
    pivots = {name: p for name, p, _ in data}
    labels = np.array([name for name, _, _ in data])
    names = np.repeat(labels, [len(t) for _, _, t in data])
    for i in range(16):
        hatch, rear = f"B hatch {i}", f"B rear {i}"
        axis = pivots[hatch] - pivots[rear]
        axis /= np.linalg.norm(axis)
        up = np.array([0., axis[2], -axis[1]])
        basis = np.column_stack(([1, 0, 0], up, axis))
        origin = pivots[hatch] - up*1.16
        points = (vertices-origin) @ basis
        for key, sign in ((hatch, -1), (rear, 1)):
            a = np.deg2rad(108*sign)
            c, s = np.cos(a), np.sin(a)
            spin = np.array([[1., 0, 0], [0, c, -s], [0, s, c]])
            mask = names == key
            p = pivots[key]
            points[mask] = ((vertices[mask]-p) @ spin.T + p-origin) @ basis
        possible = (points[:, :, 2].max(1) > back) & (points[:, :, 2].min(1) < front)
        local, tags = points[possible], names[possible]
        near = (local[:, :, :2].max(1) > -radius).all(1) & (local[:, :, :2].min(1) < radius).all(1)
        local, tags = local[near], tags[near]
        for j in np.flatnonzero(distances(local[:, :, :2]) < radius):
            poly = cut(cut(local[j], back, 1), front, -1)
            if len(poly) >= 3:
                assert distances(poly[None, :, :2])[0] >= radius, (i, tags[j])
    print("All 16 display corridors clear of overlapping scenery and opened covers.")


if __name__ == "__main__":
    check()
