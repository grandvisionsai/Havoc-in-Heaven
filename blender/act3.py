"""Act 3: shot 0 belongs to the palace set, 1-4 to the giant"""
import act2 as A, giant as B
_ = lambda sh: A if sh.k == 0 else B
def material(sh, i, H): return _(sh).material(sh, i, H)
def skip(sh, r): return _(sh).skip(sh, r)
def setup(sh, H, opt): return _(sh).setup(sh, H, opt)
def look(sh, fr, opt): return _(sh).look(sh, fr, opt)
def frame(sh, H, fr, c, opt): return _(sh).frame(sh, H, fr, c, opt)
