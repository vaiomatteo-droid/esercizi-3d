"""Flywheel platform: a low black deck with one spiral disc in front of its middle. The strap winds on the axle of the disc, between the two mats.
Drawn from plain measurements, without a brand. Write the disc again with: python3 motions/flywheel.py"""
import numpy as np
from body import V, X, Y, Z, unit, rot
from flow import skin_part
from shapes import Mesh, lathe, STEEL, DARK

BLACK, MATT, WHITE, WEB, HOOK, STRAP_ = 0x23272C, 0x3A4048, 0xF1F3F4, 0x2B2F36, 0xD4DCDE, 0x6F757C
TOP, R, SPOOL = .135, .185, .050          # height of the deck, radius of a disc, radius on which the strap winds

def disc():
    """Disc about z with five white spiral arms on both faces."""
    m = Mesh(); lathe(m, V(0, 0, -.012), Z, [(0, 0), (0, R - .004), (.004, R), (.020, R), (.024, R - .004), (.024, 0)], DARK, 64)
    r = np.linspace(.034, R - .022, 26); turn = 2.5 * (r - r[0]) / (r[-1] - r[0]); half = np.pi / 5 * .5
    for s in (-1, 1):
        for k in range(5):
            a = turn + k * 2 * np.pi / 5; q = np.array([[np.cos(a + d) * r, np.sin(a + d) * r, np.full(len(r), s * .0132)] for d in np.linspace(-half, half, 5)]).transpose(0, 2, 1); v = q.reshape(-1, 3); n = len(r); tri = []
            for i in range(4):
                for j in range(n - 1): p = i * n + j; t = [(p, p + 1, p + n + 1), (p, p + n + 1, p + n)]; tri += t if s > 0 else [x[::-1] for x in t]
            m.add(v, np.tile([0, 0, s], (len(v), 1)), tri, WHITE)
        lathe(m, V(0, 0, s * .012), V(0, 0, s), [(0, .026), (.012, .024), (.012, 0)], STEEL, 24)
    return m

def ring(g, i, y, tilt=0., n=20, gap=.007):
    """Points around the hips, y above the hip joints, in the plane of the pelvis."""
    P0, P = (g.M[k][g.J.index('pelvis')][:, :3] for k in (0, i)); d = (skin_part(g.b, ('pelvis', 'chest', 'thigh'), 1).pose(g.M[0]) - g.at('hips', 0)) @ P0; d = d[abs(d[:, 1] - y) < .012] - V(0, y, 0); c = g.at('hips', i) + P @ V(0, y, 0)
    a = np.linspace(0, 2 * np.pi, 73)[:-1]; far = np.array([(d[:, 0] * np.sin(t) + d[:, 2] * np.cos(t)).max() for t in a]) + gap      # distance of the tangent in every direction: the belt is tight
    out = []
    for t in np.linspace(0, 2 * np.pi, n + 1):
        w = np.cos(a - t); k = w > .2; out.append(min(far[k] / w[k]))
    t = np.linspace(0, 2 * np.pi, n + 1); return np.array([c + P @ V(np.sin(x) * r, 0, np.cos(x) * r) for x, r in zip(t, out)])

def belt(g, y=.085, n=20):
    """A wide belt around the hips. Returns f(i, turn): a point on it, 0 in front."""
    for off in (-.021, 0, .021):
        L = np.array(g.over(lambda i: ring(g, i, y + off, n=n)))
        for j in range(n): g.moving.append([0, .023, .023, WEB]); g.ends.append(np.concatenate([L[:, j], L[:, j + 1]], 1))
    return lambda i, j: ring(g, i, y - .021, n=n)[j]

def spin(length):
    """Turn of the disc in radians. The strap unwinds on the way up, the disc turns on and winds it up again on the way down, stops at the
    bottom and starts the other way. So every other repetition turns the other way."""
    L = np.asarray(length, float); d = np.diff(L, prepend=L[0]); sign, a, out = 1, 0., []
    for j, x in enumerate(d):
        if j > 1 and x > 1e-5 and d[j - 1] <= 1e-5 and L[j - 1] < L.min() + .25 * np.ptp(L): sign = -sign      # the lowest point
        a += sign * abs(x) / SPOOL; out.append(a)
    return np.array(out)

AXLE = TOP + .062      # height of the axle, just above the deck
def platform(g, wide=1.02, deep=.62, z=.04):
    """The deck, the mats, the axle in its bearings. Returns the place where the strap leaves the axle."""
    g.box([0, TOP - .04, z], [wide, .07, deep], BLACK, .010)
    for s in (-1, 1):
        g.box([s * .285, TOP - .004, z], [.41, .010, deep - .06], MATT, .004)
        for q in (-1, 1): g.tube([s * (wide / 2 - .07), 0, z + q * (deep / 2 - .07)], [s * (wide / 2 - .07), TOP - .07, z + q * (deep / 2 - .07)], .024, STEEL)
    for q in (-.17, deep / 2 - .05): g.box([0, TOP + .038, z + q], [.075, .082, .04], BLACK, .008)      # bearings
    g.tube([0, AXLE, z - .19], [0, AXLE, z + deep / 2 + .05], .014); g.tube([0, AXLE, z - .05], [0, AXLE, z + .05], .026, STRAP_)
    return V(0, AXLE + .026, z)

def discs(g, length, deep=.62, z=.04):
    from gym import places
    c = V(0, AXLE, z + deep / 2 + .05); g.rigid.append('flywheel-disc')
    g.ways.append(places([np.concatenate([rot(Z, np.degrees(x)), c[:, None]], 1) for x in spin(g.over(length))]))

def harness(g):
    """Belt, two short straps, a ring and the strap to the axle."""
    out = platform(g); at = belt(g)
    hook = lambda i: (lambda p: p + unit(out - p) * .20)((at(i, 1) + at(i, -2)) / 2)
    for j in (2, -3): g.move(1, .026, .006, WEB, lambda i, j=j: at(i, j), hook)
    g.move(0, .034, .034, HOOK, hook, lambda i: hook(i) + unit(out - hook(i)) * .045)
    end = lambda i: hook(i) + unit(out - hook(i)) * .045
    g.move(1, .024, .005, 0x6F757C, end, lambda i: out); discs(g, lambda i: float(np.linalg.norm(end(i) - out)))

if __name__ == '__main__':
    from rig import ROOT
    disc().save(ROOT / 'data/equipment', 'flywheel-disc')
