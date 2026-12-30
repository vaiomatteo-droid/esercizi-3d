"""Flywheel (isoinertial) training. Two repetitions make one loop, because the disc turns the other way in every other repetition."""
from lib import *
from flywheel import harness, TOP

TWICE = [(0, 0), (.27, 1), (.50, 0), (.77, 1), (1, 0)]      # up with force, a little slower on the way down
ex('Spacewheel Squat', 'q g.85 ad.5 h.35 co.3', [dict(drop=.006, lean=3), dict(drop=.250, lean=31)], 5.6, TWICE, dict(fw=.135, fo=20, kn=(.40, 0, 1), **CHEST), camera=(.75, .22, 1), gear=harness, raised=lambda S: TOP + .001)
