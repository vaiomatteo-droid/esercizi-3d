"""Flywheel (isoinertial) training. Two repetitions make one loop, because the disc turns the other way in every other repetition."""
from lib import *
import numpy as np
from flywheel import harness, triangle, straight_bar, TOP, WIDE

TWICE = [(0, 0), (.27, 1), (.50, 0), (.77, 1), (1, 0)]      # up with force, a little slower on the way down
ex('Spacewheel Squat', 'q g.85 ad.5 h.35 co.3', [dict(drop=.006, lean=3), dict(drop=.250, lean=31)], 5.6, TWICE, dict(fw=.135, fo=20, kn=(.40, 0, 1), **CHEST), camera=(.75, .22, 1), gear=harness, raised=lambda S: TOP + .001)

# sitting on the floor behind the short side, the soles against its edge
EDGE = lambda S: .825 * S + .05
def sole(k, sw, p): a = np.radians(7); s = -1 if k == 'L' else 1; return V(s * .135 * p['S'], .150, EDGE(p['S'])), V(0, np.sin(a), -np.cos(a)), V(0, np.cos(a), np.sin(a))
ex('Spacewheel Seated Row', 'ub la.9 rd.6 bi.6 tp.5 lb.4', [dict(h=(-.13, -.13, .59), lean=10, bend=4), dict(h=(-.125, -.275, .222), lean=-7, bend=-3)], 5.2, [(0, 0), (.21, 1), (.50, 0), (.71, 1), (1, 0)],
   dict(hip=(0, 0, 0), floor=.014, kn=(.26, 1, .2), th=(0, 1, 0), el=(.46, -.6, -1)), root='rest', on=('pelvis', 'thigh'), leg='on', step=sole, arm='ik', rig='grip', gear=triangle(lambda S: EDGE(S) + .003 + WIDE / 2), camera=(1, .28, .55))

# standing on the deck, a straight bar close to the legs, the strap between the feet
import sets.d_hinge as hinge
hinge.rdl('Spacewheel Romanian Deadlift', hinge.HM, 64, .055, dict(fw=.105, fo=10, gw=.168), sec=5.6, prop=None, times=TWICE, rig='grip', load=.2, gear=straight_bar, raised=lambda S: TOP + .001, camera=(.95, .22, .8))

# along the deck: a foot on each mat, the axle and the strap between them
import sets.b_lunge as lunge
def between(g): z = (g.at('ankleL')[2] + g.at('ankleR')[2]) / 2 + .06; harness(g, z, True)
ex('Spacewheel Split Squat', lunge.M + ' co.3', [dict(drop=.045, lean=3), dict(drop=.188, lean=8)], 5.6, TWICE, {**lunge.ON, 'fw': .066, **lunge.SPLIT, 'h': (-.128, -.15, .27), 'th': (.1, 1, .15), 'el': (.8, -1, -.1)}, arm='ik', af='c', root='high', gear=between, raised=lambda S: TOP + .001, camera=(1, .22, .6))
