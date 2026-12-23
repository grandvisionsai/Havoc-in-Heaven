# per shot: con contrast, piv pivot, sat saturation, blk black point, gain r g b; at(n) for changes inside a shot
def _day(**k): return dict(con=.26, piv=.44, sat=1.12, blk=.035, gain=(1.02, 1., .985)) | k
GRADE.update({(2, k): _day() for k in range(6)})
GRADE[2, 0] = _day(con=.32, blk=.055, sat=1.16)
GRADE[2, 1] = _day(con=.19, piv=.38, blk=.012, gain=(1.07, 1.035, 1.0))      # he runs in the shade of the columns: keep the figure readable
GRADE[2, 2] = _day(con=.17, piv=.36, blk=.006)      # ... and turns to the lens there: his cape must not sink into black
def _ding(n):     # the cauldron hangs against the light and fills half the picture: open its shadows while he is at it, back to the common look when the blast lights it up
    f = lambda a, b: (lambda q: q * q * (3 - 2 * q))(min(max((n - a) / (b - a), 0.), 1.)); u = f(10., 22.) * (1 - f(49., 59.)); return dict(con=.26 - .09 * u, piv=.44 - .08 * u, blk=.035 - .027 * u)
GRADE[2, 4] = _day(at=_ding)
def _boom(n):     # after the blast the road dives into shade: the shadows open until they match the gate scene that follows without a cut
    u = min(max((n - 66.) / 34., 0.), 1.); u = u * u * (3 - 2 * u); return dict(gain=(1.02 + .10 * u, 1. + .10 * u, .985 + .10 * u), con=.30 - .12 * u, piv=.44 - .09 * u, blk=.045 - .039 * u, sat=1.12 - .02 * u)
GRADE[2, 5] = _day(con=.30, blk=.045, at=_boom)
GRADE[3, 0] = _day(con=.28, sat=1.10)
def _climb(n):    # the laugh between two lightning strikes stays readable, then it falls back into the dark
    u = min(max((n - 26.) / 5., 0.), 1.) * min(max((39. - n) / 7., 0.), 1.); u = u * u * (3 - 2 * u)
    v = max(0., 1 - abs(n - 46.7) / 3.2); v = v * v * (3 - 2 * v)          # the burst of light: more contrast high up, so that the clouds keep a form
    w = max(0., 1 - abs(n - 50) / 5.); return dict(gain=(1 + .20 * u + .05 * w, 1 + .17 * u, 1 + .14 * u - .03 * w), con=.12 + .10 * w + .42 * v, piv=.42 + .32 * v, sat=1.04 + .03 * u + .08 * w)
GRADE[4, 0] = dict(at=_climb)
def _end(n):      # the last frames go fully black, sun included
    w = min(max((n - 116) / 3.2, 0.), 1.); w = 1 - w * w * (3 - 2 * w); return dict(gain=(1.045 * w, 1.01 * w, .985 * w))
GRADE[4, 5] = dict(con=.16, sat=1.09, at=_end)
def _realm(n):    # begins like 4:3 (almost ungraded) and gets its contrast over a second and a half: no second jump on top of the change of scene
    u = min(max(n / 36., 0.), 1.); u = u * u * (3 - 2 * u); return dict(con=.12 + .10 * u, sat=1.05 + .09 * u, blk=.018 * u, gain=(1.10, 1.06 - .015 * u, 1.03 - .045 * u))
GRADE[4, 4] = dict(con=.22, piv=.40, sat=1.14, blk=.018, gain=(1.10, 1.045, .985), at=_realm)      # the realm: morning gold in the haze, richer greens and blossom (sat 1.20 burnt the golden cloud)

def _gate(n):      # the storm swallows the noon light before the cut to the giant
    u = min(max((n - 40.) / 40., 0.), 1.); u = u * u * (3 - 2 * u); o = 1.; return dict(gain=(1.02 + .10 * o - .26 * u, 1. + .10 * o - .20 * u, .985 + .10 * o - .10 * u), sat=1.10 - .08 * u, con=.28 - .10 * o, piv=.44 - .09 * o, blk=.030 - .024 * o)      # ... but only a little: with half the light the gate and the cliffs behind it were a black wall
GRADE[3, 0] = _day(con=.28, sat=1.10, at=_gate)
