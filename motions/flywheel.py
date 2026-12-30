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

AXLE, WIDE, DEEP = TOP + .062, 1.02, .62      # height of the axle, just above the deck; length and depth of the deck
def platform(g, z=.04, end=False):
    """The deck, the mats, the axle in its bearings, the middle of the axle at z. end: the short side looks at the body and the disc
    is at its side. Returns the place where the strap leaves the axle."""
    P = (lambda x, y, d: [d, y, z + x]) if end else (lambda x, y, d: [x, y, z + d]); B = (lambda w, h, l: [l, h, w]) if end else (lambda w, h, l: [w, h, l])
    g.box(P(0, TOP - .04, 0), B(WIDE, .07, DEEP), BLACK, .010)
    for s in (-1, 1):
        g.box(P(s * .285, TOP - .004, 0), B(.41, .010, DEEP - .06), MATT, .004)
        for q in (-1, 1): g.tube(P(s * (WIDE / 2 - .07), 0, q * (DEEP / 2 - .07)), P(s * (WIDE / 2 - .07), TOP - .07, q * (DEEP / 2 - .07)), .024, STEEL)
    for q in (-.17, DEEP / 2 - .05): g.box(P(0, TOP + .038, q), B(.075, .082, .04), BLACK, .008)      # bearings
    g.tube(P(0, AXLE, -.19), P(0, AXLE, DEEP / 2 + .05), .014); g.tube(P(0, AXLE, -.05), P(0, AXLE, .05), .026, STRAP_)
    return V(0, AXLE + .026, z)

def discs(g, length, z=.04, end=False):
    from gym import places
    c = V(DEEP / 2 + .05, AXLE, z) if end else V(0, AXLE, z + DEEP / 2 + .05); R0 = rot(Y, 90) if end else np.eye(3); g.rigid.append('flywheel-disc')
    g.ways.append(places([np.concatenate([R0 @ rot(Z, np.degrees(x)), c[:, None]], 1) for x in spin(g.over(length))]))

def triangle(z):
    """Triangle handle on the strap, the short side of the deck at the feet. z: the middle of the axle from the hips, in metres(S)."""
    def g_(g):
        c = z(g.S); out = platform(g, c, True); g.mat(-.34, .40, .56); clip = lambda i: g.mid(i) + unit(out - g.mid(i)) * .13; end = lambda i: clip(i) + unit(out - clip(i)) * .045
        for k in 'LR':
            g.handle(k, .06)
            for q in (-.056, .056): g.rod(clip, lambda i, k=k, q=q: g.grip(k, i) + g.across(k, i) * q, .006)
        g.move(0, .030, .030, HOOK, clip, end); g.move(1, .024, .005, STRAP_, end, lambda i: out); discs(g, lambda i: float(np.linalg.norm(end(i) - out)), c, True)
    return g_

def harness(g, z=.04, end_=False):
    """Belt, two short straps, a ring and the strap to the axle. end_: the body looks along the deck."""
    out = platform(g, z, end_); at = belt(g)
    hook = lambda i: (lambda p: p + unit(out - p) * .20)((at(i, 1) + at(i, -2)) / 2)
    for j in ((1, -2) if end_ else (2, -3)): g.move(1, .026, .006, WEB, lambda i, j=j: at(i, j), hook)
    g.move(0, .034, .034, HOOK, hook, lambda i: hook(i) + unit(out - hook(i)) * .045)
    end = lambda i: hook(i) + unit(out - hook(i)) * .045
    g.move(1, .024, .005, STRAP_, end, lambda i: out); discs(g, lambda i: float(np.linalg.norm(end(i) - out)), z, end_)

def straight_bar(g, more=.11):
    """A straight bar with a ring in its middle, on the strap."""
    out = platform(g); g.bar(more, .0145); m = lambda i: g.mid(i); w = lambda i: unit(out - m(i)); end = lambda i: m(i) + w(i) * .105
    g.rod(lambda i: m(i) - V(.022, 0, 0), lambda i: m(i) + V(.022, 0, 0), .023, DARK); g.move(1, .026, .008, WEB, m, lambda i: m(i) + w(i) * .06); g.move(0, .030, .030, HOOK, lambda i: m(i) + w(i) * .06, end)
    g.move(1, .024, .005, STRAP_, end, lambda i: out); discs(g, lambda i: float(np.linalg.norm(end(i) - out)))

if __name__ == '__main__':
    from rig import ROOT
    disc().save(ROOT / 'data/equipment', 'flywheel-disc')
