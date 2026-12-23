"""all finished frames under one name: out/bl/end/end_<ak>_<nnnn>.png (hard links; a frame repaired by hand in out/bl/touch wins over fin9, and that over fin)"""
import os, sys
N = {'10':92,'11':107,'12':62,'13':108,'20':102,'21':83,'22':74,'23':95,'24':105,'25':107,'30':84,'31':126,'32':59,'33':93,'34':196,'40':96,'41':67,'42':68,'43':129,'44':172,'45':172}
os.makedirs('out/bl/end', exist_ok=True); miss = {}; new = 0
for k, m in N.items():
    for n in range(m):
        t = f'out/bl/end/end_{k}_{n:04d}.png'; s = next((p for p in (f'out/bl/touch/touch_{k}_{n:04d}.png', f'out/bl/fin9/fin9_{k}_{n:04d}.png', f'out/bl/fin/fin_{k}_{n:04d}.png') if os.path.exists(p) and os.path.getsize(p) > 1e5), None)
        if not s: miss.setdefault(k, []).append(n); os.path.exists(t) and os.remove(t); continue
        if os.path.exists(t):
            if os.path.samefile(s, t): continue
            os.remove(t)
        os.link(s, t); new += 1
def r(L):
    o = []; 
    for x in L:
        if o and x == o[-1][1] + 1: o[-1][1] = x
        else: o.append([x, x])
    return ','.join(f'{a}-{b}' if a != b else str(a) for a, b in o)
print('new', new, 'of', sum(N.values()), '| missing', sum(map(len, miss.values())), {k: r(v) for k, v in miss.items()})
