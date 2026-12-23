"""Acts 4 and 5: shots 0-2 storm, 3-5 realm"""
import storm as A, realm as B
_ = lambda sh: A if sh.k < 3 else B
def material(sh, i, H): return _(sh).material(sh, i, H)
def skip(sh, r): return _(sh).skip(sh, r)
def setup(sh, H, opt): return _(sh).setup(sh, H, opt)
def look(sh, fr, opt): return _(sh).look(sh, fr, opt)
def frame(sh, H, fr, c, opt): return _(sh).frame(sh, H, fr, c, opt)
