"""holes.py [film ...]: finds holes (long runs of zero bytes) in the exported motion data and says what they hit"""
import sys, os, json, numpy as np
tot=0
for film in sys.argv[1:] or ['film14_melt']:
    D=f'out/bl/{film}/'; nf=0
    for fn in sorted(os.listdir(D)):
        if '.bin' not in fn: continue
        b=np.fromfile(D+fn,np.uint8); n8=len(b)//8; z=b[:n8*8].view(np.uint64)==0; e=np.flatnonzero(np.diff(np.concatenate([[0],z.view(np.int8),[0]]))); a,c=e[::2]*8,e[1::2]*8; k=np.flatnonzero((c-a)>=2048); H=[(int(a[i]),int(c[i]-a[i])) for i in k]
        if not H: continue
        al=[(o%4096==0,(o+l)%4096==0,o%65536==0) for o,l in H]
        print(film,fn,f'{len(b)/1e6:.0f} MB',len(H),'zero runs >= 2 KB; total KB',sum(l for _,l in H)//1024,'| start on 4 KB border',sum(x[0] for x in al),'end on 4 KB border',sum(x[1] for x in al),'start on 64 KB',sum(x[2] for x in al),'| first',H[:4],'biggest',max(l for _,l in H))
