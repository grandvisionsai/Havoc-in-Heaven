"""Sun Wukong's facial performance, written like a dope sheet in film seconds.
Every shot has emotional beats; each muscle group answers a beat with its own small delay (eyes and brows lead, cheeks follow, mouth and jaw come last) and settles like something with mass.
Eyes aim at real things (peach, lens, giant ...), jump instead of drifting, converge on near targets, and blink.
Order inside every beat: eyes, left brow, right brow, cheeks, left corner of the mouth, right corner, jaw. Each change is prepared by a small counter move and overshoots a little; holds keep growing slowly."""
import math, numpy as np
EX = dict(   # every happy face smiles with cheeks and lower lids and lifts the inner brow; brows come down only when he means it. L and R never match
    calm=dict(lidL=.20, lidR=.23, smile=.48, smirk=.16, cheek=.20, browUpL=.18),
    awe=dict(browUpL=.95, browUpR=.88, browIn=.60, wideL=.32, wideR=.28, jaw=.36, pucker=.15, smile=.58, cheek=.20, pupil=.6),
    soft=dict(smile=.92, smirk=.14, cheek=.42, squint=.05, lidL=.12, lidR=.15, browUpL=.45, browUpR=.36, browIn=1.05, pupil=.7),
    smug=dict(smile=.80, smirk=.62, lidL=.34, lidR=.42, browUpL=.98, browUpR=.42, browIn=.10, squint=.10, cheek=.45, cheekL=.35),
    sly=dict(smirk=1.05, smile=.55, squintR=.28, squint=.12, browUpL=1.10, browUpR=.15, browIn=.10, lidR=.30, lidL=.12, cheekL=.80, cheek=.28),
    grin=dict(grin=.62, smile=.78, smirk=.30, cheek=.90, squint=.22, browUpL=.72, browUpR=.45, browIn=.28, jaw=.12, lidL=.08, lidR=.13),
    delight=dict(grin=.62, smile=.95, smirk=.12, jaw=.42, cheek=1.1, squint=.34, browUpL=.98, browUpR=.80, browIn=.50, pupil=.4),
    laugh=dict(grin=.55, smile=1.05, smirk=.12, jaw=.78, cheek=1.2, squint=.62, browUpL=.80, browUpR=.66, browIn=.75, lidL=1., lidR=1.),
    mirth=dict(grin=.58, smile=1.0, smirk=.25, jaw=.55, cheek=1.15, squint=.42, browUpL=.98, browUpR=.60, browIn=.50, lidL=.08, lidR=.16),      # still laughing, eyes open again
    thrill=dict(grin=.55, smile=.85, jaw=.58, cheek=.95, squint=.10, browUpL=1.0, browUpR=.82, browIn=.35, flare=.5, wideL=.25, wideR=.18),
    fierce=dict(grin=.60, smile=.48, smirk=.48, angry=.58, squint=.30, cheek=.60, nose=.12, flare=.9, jaw=.10, browUpL=.32),
    grit=dict(grin=.72, smile=.20, smirk=.15, nose=.45, angry=.80, squint=.52, squintR=.12, cheek=.70, flare=1., jaw=.03),
    snarl=dict(nose=.8, sneerL=.60, sneerR=.42, angry=.95, jaw=.42, grin=.45, squint=.35, flare=1.),
    roar=dict(nose=.45, sneerL=.32, sneerR=.22, angry=.70, jaw=1.0, grin=.55, smile=.25, squint=.22, cheek=.5, flare=1.),
    whoop=dict(jaw=1.0, grin=.20, smile=.82, smirk=.10, blow=.14, cheek=.95, browUpL=1.12, browUpR=.98, browIn=.55, wideL=.15, wideR=.10, squint=.05),
    ecstasy=dict(jaw=1.12, grin=.52, smile=1.10, smirk=.12, cheek=1.0, browUpL=1.40, browUpR=1.15, browIn=.70, wideL=.55, wideR=.45, squint=.0, flare=.6, pupil=.5),      # head thrown back, laughing at the whole sky
    ohh=dict(pucker=.55, blow=.58, jaw=.30, browUpL=1.18, browUpR=1.02, browIn=.5, wideL=.55, wideR=.48, pupil=.3),
    what=dict(press=.15, smirkR=.45, smile=.05, frown=.10, browUpL=1.25, browUpR=.0, angry=.06, lidL=.12, lidR=.42, squintR=.25, cheekR=.25),
    oho=dict(smile=.80, smirk=.42, cheek=.45, cheekL=.30, browUpL=1.18, browUpR=.50, browIn=.15, squintR=.15, lidL=.10, lidR=.24),
    bored=dict(press=.35, frown=.20, smirkR=.28, lidL=.60, lidR=.66, browUpL=.98, browUpR=.70, browIn=.25, puff=.12),
    plot=dict(angry=.22, squint=.34, smile=.75, smirk=.72, cheek=.45, cheekL=.35, lidL=.22, lidR=.30, browUpL=1.0, browUpR=.05),
    brace=dict(grin=.42, smile=.40, cheek=.55, cheekR=.45, squint=.25, squintR=.35, lidL=.20, lidR=.35, browUpL=.95, browUpR=.20, browIn=.70, nose=.12),      # this is going to hurt
    ouch=dict(lidR=1., cheekR=1.1, lidL=.80, cheekL=.5, nose=.65, sneerR=.60, sneerL=.20, grin=.60, frown=.22, angry=.45, squint=.45, browUpL=.45, browIn=.75, jaw=.02),
    curious=dict(browUpL=1.08, browUpR=.70, browIn=.50, wideL=.22, wideR=.16, pucker=.16, smile=.64, smirk=.16, cheek=.25, pupil=.4),
    whistle=dict(pucker=1.0, blow=.06, press=.42, lidL=1., lidR=1., browUpL=1.15, browUpR=.85, browIn=.45, cheek=.35, smile=.25),
    inhale=dict(puff=1.2, pucker=.30, press=.30, browUpL=1.1, browUpR=.75, browIn=.4, wideL=.16, wideR=.08, smile=.25, cheek=.25, flare=1.),
    sip=dict(puff=1.35, pucker=.34, press=.30, smile=.35, smirk=.12, browUpL=1.18, browUpR=.85, browIn=.45, wideL=.20, wideR=.12, cheek=.22, flare=.8),
    blowing=dict(pucker=.95, blow=.30, browUpL=.98, browUpR=.68, browIn=.45, squint=.26, lidL=.12, lidR=.17, cheek=.35, puff=.80),
    knave=dict(smirk=1.08, smile=.72, grin=.28, cheekL=.80, cheek=.40, browUpL=1.22, browUpR=.35, browIn=.25, squint=.10, squintR=.20, lidR=.24, lidL=.06),      # the crooked grin of the opening close-up
    wink=dict(smirk=1.10, smile=.85, grin=.42, jaw=.10, cheekL=.80, cheek=.48, browUpL=.95, browUpR=.80, browIn=.45, squint=.10, wideR=.10),
)
# time, expression (or overrides), seconds to settle
CHASE = [(48.94, 'delight', .24), (49.34, 'awe', .24), (50.9, 'thrill', .15), (51.42, 'whoop', .16), (51.74, dict(EX['mirth'], lidL=0., lidR=0., squint=.12, wideL=.25, wideR=.20, browUpL=1.35, browUpR=1.0, jaw=.80), .16), (51.98, 'laugh', .12), (52.14, 'mirth', .14), (52.40, 'thrill', .18), (53.2, 'delight', .2), (54.48, 'whoop', .14), (54.70, 'mirth', .14), (54.90, 'fierce', .12)]      # the long take: down into the realm with us, over the lake, up the staff
CRY = dict(EX['roar'], nose=.08, sneerL=.05, sneerR=.0, angry=.20, smile=.85, smirk=.22, grin=.42, cheek=.95, browUpL=.95, browUpR=.40, browIn=.30, jaw=.95, wideL=.12)      # the slam: a happy battle cry
BEATS = {
 (1, 0): [(-1, dict(EX['plot'], lidL=.06, lidR=.14, squint=.22, angry=.06, smile=.95, cheek=.62, browUpR=.18, browIn=.15), .3), (.66, 'curious', .20), (.86, dict(EX['grin'], pupil=.4, squint=.06, lidL=.0, lidR=.05, cheek=.78, browUpL=1.02, browUpR=.66, browIn=.45), .26), (1.40, 'sly', .24), (1.78, dict(EX['awe'], jaw=.52, smile=.80), .29), (2.06, 'delight', .22), (2.46, 'knave', .28), (2.84, 'wink', .18), (3.26, 'laugh', .26)],
 (1, 1): [(3.9, 'laugh', .2), (4.0, 'mirth', .22), (4.45, 'grit', .24), (4.95, 'whoop', .26), (5.7, 'delight', .3), (6.02, dict(EX['thrill'], smirk=.45, cheekL=.40, browUpL=1.25, browUpR=.55), .22), (6.26, dict(EX['delight'], jaw=.34, browUpL=1.15, browUpR=.80, squint=.16), .26), (6.72, 'grin', .24), (6.88, 'smug', .28)],
 (1, 2): [(6.72, 'grin', .24), (6.88, 'smug', .28), (7.18, 'what', .20), (7.62, dict(EX['bored'], lidL=.28, lidR=.38), .26), (8.04, 'knave', .33), (8.44, 'delight', .24), (8.8, 'fierce', .2)],
 (1, 3): [(8.9, 'fierce', .2), (9.10, dict(EX['sly'], grin=.55, browUpL=1.25, cheek=.55, nose=.08), .20), (9.36, dict(EX['smug'], lidL=1., lidR=1.), .20), (9.56, 'whistle', .20), (9.96, dict(EX['smug'], smile=1.0, cheek=.8), .10), (10.10, dict(EX['sly'], lidL=0., squint=.04, wideL=.22, lidR=.42), .18), (10.30, 'grin', .16), (10.44, 'grit', .12), (10.64, 'laugh', .20), (10.92, 'mirth', .16), (11.06, 'ohh', .24), (11.32, 'thrill', .22)],
 (2, 0): [(11.9, 'thrill', .2), (13.4, 'whoop', .3), (14.3, 'thrill', .3)], (2, 1): [(15.4, 'thrill', .2), (16.1, 'grit', .2), (16.7, 'delight', .3), (17.4, 'fierce', .2)], (2, 2): [(17.9, 'fierce', .2), (18.42, 'delight', .24), (19.02, 'wink', .16), (19.42, dict(EX['fierce'], angry=.05, smile=.80, cheek=.95, browUpL=.75, browUpR=.30, browIn=.25, jaw=.06), .20), (19.6, 'thrill', .3)], (2, 3): [(19.9, 'thrill', .2), (20.8, 'whoop', .3), (21.8, 'grin', .3)],
 (2, 4): [(22.4, 'grin', .2), (22.76, 'plot', .22), (23.12, dict(EX['fierce'], wideL=.25, wideR=.2, squint=.10), .20), (23.47, dict(EX['whoop'], wideL=.45, wideR=.38), .12), (23.80, dict(EX['delight'], browUpR=1.15, browUpL=.75, squint=.10, wideR=.22, cheek=.75), .26), (24.14, dict(EX['knave'], smirk=.30, smirkR=1.0, cheekL=.30, cheekR=.55, browUpL=.35, browUpR=1.25, squint=.02, squintR=0., lidR=0., lidL=.24, wideR=.25), .28), (24.5, 'mirth', .3)], (2, 5): [(24.9, 'delight', .2), (25.76, 'laugh', .26), (26.2, 'mirth', .2), (26.8, 'thrill', .3)],
 (3, 0): [(27.4, 'thrill', .2), (28.5, 'whoop', .24), (28.8, 'ohh', .16), (29.1, 'grit', .2), (29.38, 'grin', .22)],
 (3, 1): [(29.1, 'grit', .2), (29.38, 'grin', .22), (30.1, 'awe', .5), (31.0, 'ohh', .3), (31.7, 'curious', .4), (32.5, 'plot', .4)], (3, 2): [(33.4, 'plot', .2), (33.9, 'what', .3), (34.6, 'bored', .35), (35.1, 'calm', .2), (35.36, 'sly', .22)],
 (3, 3): [(35.1, 'calm', .2), (35.36, 'sly', .22), (35.78, 'knave', .34), (36.30, dict(EX['curious'], smirk=.35), .16), (36.40, 'brace', .10), (36.49, dict(EX['ouch'], lidL=.16, squint=.38), .06), (36.66, dict(EX['brace'], squint=.05, squintR=.10, lidL=0., lidR=.0, wideL=.35, wideR=.25, browUpR=.75, jaw=.14), .12), (36.84, dict(EX['oho'], smile=1.0, cheek=.6, grin=.20), .22), (37.12, 'sip', .30), (37.42, dict(EX['blowing'], puff=1.25, browUpL=1.15, browUpR=.90), .10), (37.62, dict(EX['blowing'], puff=1.30, browUpL=1.25, browUpR=.90, browIn=.60, squint=.14, cheek=.45), .30), (37.98, dict(EX['blowing'], browUpL=1.62, browUpR=1.0, browIn=.62, lidL=.0, lidR=.10, squint=.22, squintR=.12, smirk=.30, smile=.30, cheek=.65, cheekL=.30, puff=1.10, blow=.24), .18), (38.24, dict(EX['blowing'], browUpL=1.30, browUpR=1.02, browIn=.85, squint=.25, cheek=1.05, nose=.10, smile=.40, puff=.62, blow=.34, lidL=1., lidR=1.), .13), (38.36, dict(press=.10, pucker=0., smile=1.05, smirk=.80, smirkR=.12, grin=.22, cheek=.85, cheekL=.85, browUpL=1.50, browUpR=1.35, browIn=.70, lidL=1., lidR=.08, squint=.16), .10), (38.68, 'knave', .16), (38.80, 'delight', .24)],
 (3, 4): [(38.8, 'delight', .2), (39.0, 'laugh', .2), (39.5, 'mirth', .24), (40.2, 'delight', .3), (40.9, 'snarl', .22), (41.3, 'roar', .25), (42.2, 'thrill', .3), (42.88, 'grit', .22)],
 (4, 0): [(42.2, 'thrill', .3), (42.88, 'grit', .22), (43.46, dict(EX['grin'], browUpL=1.45, browUpR=1.18, browIn=1.0, wideL=.25, wideR=.16, squint=.05), .20), (43.72, dict(EX['grin'], browUpL=1.15, browUpR=.80, browIn=.85), .20), (43.84, 'mirth', .24), (44.10, 'whoop', .22), (44.42, 'fierce', .26), (44.60, dict(EX['fierce'], angry=.30, browUpL=.80, smile=.75), .20), (44.90, 'ecstasy', .20), (45.24, dict(EX['mirth'], jaw=.80, cheek=.92, browUpL=1.35, browUpR=.80, lidL=.0, lidR=.0, wideL=.22, wideR=.12, squint=.08), .20)],
 (4, 1): [(44.90, 'ecstasy', .20), (45.24, dict(EX['mirth'], jaw=.80, cheek=.92, browUpL=1.35, browUpR=.80, lidL=.0, lidR=.0, wideL=.22, wideR=.12, squint=.08), .20), (45.72, dict(EX['grit'], angry=.22, nose=.12, smile=.62, squint=.30), .24), (46.5, 'whoop', .3), (46.80, dict(EX['grit'], nose=.15, angry=.45, smile=.75, smirk=.30, cheek=.80, squint=.34, browUpL=.35, jaw=0.), .14), (47.12, dict(CRY, jaw=1.08), .09), (47.40, dict(EX['snarl'], angry=.55, smile=.50, nose=.40), .14)],
 (4, 2): [(47.12, dict(CRY, jaw=1.08), .09), (47.40, dict(EX['snarl'], angry=.55, smile=.50, nose=.40), .14), (47.60, dict(EX['roar'], jaw=.55, smile=.45), .22), (47.84, dict(EX['roar'], jaw=.85, smile=.70, angry=.40, nose=.2), .22), (48.10, 'grit', .34), (48.5, 'awe', .4), (48.94, 'delight', .24), (49.34, 'awe', .24)], (4, 3): CHASE, (4, 4): CHASE,
 (4, 5): [(54.70, 'mirth', .14), (54.90, 'fierce', .12), (55.12, 'whoop', .12), (55.42, 'grit', .06), (55.62, 'delight', .22), (55.98, dict(EX['soft'], smile=1.20, smirk=.45, grin=.34, jaw=.08, cheek=.90, squint=.12, browIn=.35, browUpL=.95, browUpR=.60, lidL=0., lidR=0.), .35), (57.10, dict(EX['calm'], browUpL=.85, browUpR=.45, smile=.66, smirk=.34), .18), (57.84, 'oho', .30), (58.26, 'knave', .30), (58.80, 'wink', .20), (59.12, dict(EX['knave'], grin=.52, smile=.90, cheek=.55, cheekL=.55, squintR=.08, jaw=.12), .24), (59.5, dict(EX['knave'], grin=.42, smile=.98, cheek=.58, cheekL=.45, squint=.04, squintR=.10, jaw=.05, lidL=.10, lidR=.22), .4)],
}
# what he looks at: 'cam' lens · 'peach' · 'handR' · (x, y) radians in his own head (x to his left, y up)
LOOK = {
 (1, 0): [(-1, 'peach'), (1.04, 'cam'), (1.74, 'peach'), (2.40, 'cam')], (1, 1): [(0, (0, 0)), (4.9, (-.2, -.1)), (5.6, 'cam'), (6.20, (.20, .05)), (6.82, 'cam')],
 (1, 2): [(0, 'cam'), (7.14, (.60, .06)), (7.56, 'cam'), (8.42, (.45, .25)), (8.7, 'cam')], (1, 3): [(0, 'cam'), (9.2, (.3, .1)), (9.98, 'cam'), (10.42, (.45, -.2)), (10.62, 'cam'), (11.04, 'peach'), (11.42, 'cam')],
 (2, 2): [(0, 'fwd'), (18.40, 'cam'), (19.46, (.1, -.1)), (19.62, 'fwd')],
 (2, 4): [(0, 'fwd'), (22.7, (0, -.28)), (23.5, (0, .25)), (24.10, 'cam')],
 (3, 1): [(0, (0, .05)), (30.1, (0, .22)), (30.8, (.1, .38)), (31.7, (-.15, .40)), (32.6, (.1, .30))], (3, 2): [(0, (.2, .35)), (34.0, (.35, .4)), (34.9, (.15, .1))],
 (3, 3): [(0, (.42, .08)), (35.68, 'cam'), (36.26, (-.42, .34)), (36.46, 'cam'), (36.68, (-.44, -.16)), (36.94, 'cam'), (37.24, (-.22, -.46)), (37.46, (.36, -.06)), (37.98, 'cam')], (3, 4): [(0, 'cam'), (39.9, (.35, .2)), (40.4, 'cam'), (40.9, (0, .3))],
 (4, 0): [(0, (0, .2)), (43.58, 'cam'), (44.40, (0, .3)), (44.95, (.05, .14)), (45.22, 'cam')], (4, 1): [(0, 'cam'), (45.75, (0, -.1)), (46.68, 'cam'), (46.98, (0, -.35))], (4, 2): [(0, (0, -.25)), (48.4, (.2, .15)), (49., 'cam')], (4, 3): [(0, 'cam'), (52.2, 'fwd')], (4, 4): [(0, 'cam'), (52.2, 'fwd'), (54.5, 'cam'), (54.88, 'fwd')],
 (4, 5): [(0, (-.22, .02)), (55.5, (.05, -.04)), (56.1, (.26, .03)), (56.7, (.12, .0)), (57.06, (.55, .05)), (57.38, 'cam')],
}
# time, which eyes, seconds held shut
BLINK = {
 (1, 0): [(1.75, 'LR', .01), (2.88, 'L', .42)], (1, 2): [(7.12, 'LR', .01), (7.55, 'LR', .01), (7.86, 'LR', .06), (8.46, 'LR', .01)], (1, 3): [(9.40, 'R', .84), (9.40, 'L', .62), (11.04, 'LR', .01)],
 (2, 2): [(18.38, 'LR', .01), (19.06, 'L', .19)], (2, 4): [(24.07, 'LR', .01)],
 (3, 1): [(30.75, 'LR', .02)], (3, 2): [(34.3, 'LR', .05)], (3, 3): [(35.64, 'LR', .02), (37.22, 'LR', .01)], (3, 4): [(40.35, 'LR', .02)],
 (4, 0): [(43.55, 'LR', .01), (44.86, 'LR', .01), (45.19, 'LR', .01)], (4, 1): [(46.6, 'LR', .02)], (4, 4): [(52.62, 'LR', .01), (54.44, 'LR', .01)], (4, 5): [(55.45, 'LR', .03), (56.62, 'LR', .08), (57.45, 'LR', .02), (58.82, 'L', .27, 1.4, .62)],
}
# small extra keys: parameter, [(time, value)] smooth
PLUS = {
 (1, 0): [('earL', [(1.33, 0), (1.42, .5), (1.55, 0)]), ('tongue', [(2.16, 0), (2.25, .55), (2.42, .5), (2.52, 0)]), ('tongueX', [(2.18, -.6), (2.46, .9)]), ('tongueY', [(2.1, .8), (2.5, .8)])],
 (1, 2): [('earL', [(7.03, 0), (7.10, .8), (7.22, .3), (7.30, .8), (7.5, 0)]), ('earR', [(7.05, 0), (7.14, .7), (7.3, 0)])],
 (1, 3): [('browUpL', [(9.62, 0), (9.69, .45), (9.76, 0), (9.83, .55), (9.90, .05), (9.97, 0), (10.17, 0), (10.21, -.7), (10.25, .15), (10.29, -.7), (10.33, 0)]), ('browUpR', [(9.64, 0), (9.71, .25), (9.78, 0), (9.85, .35), (9.95, 0)]), ('blow', [(9.60, 0), (9.67, .12), (9.74, .0), (9.81, .14), (9.90, 0)]), ('puff', [(9.60, 0), (9.68, .35), (9.75, .05), (9.83, .40), (9.94, 0)]), ('earL', [(9.66, 0), (9.72, .5), (9.80, 0)]), ('earR', [(9.80, 0), (9.86, .6), (9.95, 0)])],
 (3, 3): [('browUpL', [(36.98, 0), (37.04, .45), (37.10, -.25), (37.17, .45), (37.24, 0)]), ('browUpR', [(36.99, 0), (37.05, .7), (37.11, -.2), (37.18, .7), (37.25, 0)]), ('blow', [(37.5, 0), (37.7, .10), (37.9, 0), (38.1, .10), (38.3, 0)]), ('puff', [(37.50, 0), (37.62, .16), (37.76, -.14), (37.90, .10), (38.04, -.12), (38.16, .06), (38.3, 0)])],
 (4, 5): [('earL', [(57.00, 0), (57.07, .9), (57.18, .3), (57.26, .8), (57.5, 0)]), ('earR', [(57.02, 0), (57.10, .6), (57.3, 0)]), ('flare', [(55, 0), (55.5, .7), (56.3, 0)])],
}
# laughter: from, to, strength. The jaw beats with the ribs (acting.js: shake, 4.6 per second)
HA = [(3.30, 4.10, 1.), (10.68, 11.06, .9), (25.80, 26.75, .7), (39.02, 40.0, 1.), (43.88, 44.12, .5), (44.98, 45.40, .8), (51.78, 52.2, .8), (59.20, 59.76, .40)]
LAG = {**{k: .100 for k in ('grin', 'smile', 'smirkR', 'sneerR', 'frown', 'press', 'pucker', 'blow', 'lowlip', 'puff')}, 'smirk': .070, 'sneerL': .070, **{k: .060 for k in ('cheek', 'cheekL', 'nose', 'flare', 'squint', 'squintL')}, 'cheekR': .085, 'squintR': .085, 'jaw': .12, 'browUpL': .015, 'browUpR': .055, 'browIn': .035, 'angry': .025}
KEYS = sorted({k for e in EX.values() for k in e})
def ss(a, b, x): t = min(max((x - a) / (b - a), 0.), 1.); return t * t * (3 - 2 * t)
def step(x):
    """answer of a slightly under-damped spring to a unit step, with a small move the other way just before; x = 1 is 'settled'"""
    if x <= -.5: return 0.
    if x <= 0: return -.06 * math.sin(math.pi * (x + .5) / .5) ** 2
    a, b = 5.2, 5.4; return 1 - math.exp(-a * x) * (math.cos(b * x) + a / b * math.sin(b * x))
def h01(n): v = math.sin(n * 127.1 + 311.7) * 43758.5453; return v - math.floor(v)
def wob(t, s, f): x = t * f + s * 17.3; i = math.floor(x); u = x - i; u = u * u * (3 - 2 * u); return (h01(i + s * 57) * (1 - u) + h01(i + 1 + s * 57) * u) * 2 - 1
def shut(t, t0, hold, rate=1., fall=1., rise=None):
    """lids fall and rise at the speed of real lids, however slowly the action runs"""
    d = t - t0; a, b = .075 * rate * fall, rise or .15 * rate; u = (d - a - hold) / b; return 0. if d < 0 else ss(0, a, d) if d < a + hold else 1 - ss(0, 1, u) if not rise else 1 - .55 * ss(0, .40, u) - .45 * ss(.45, 1, u)      # rise: a slow opening in two steps, half open first
def track(L, t):
    if t <= L[0][0]: return L[0][1]
    for (a, x), (b, y) in zip(L, L[1:]):
        if t < b: return x + (y - x) * ss(a, b, t)
    return L[-1][1]
GROW = ('smile', 'smirk', 'cheek', 'cheekL', 'browUpL', 'grin')      # a held smile keeps growing a little
def expression(key, t):
    B = BEATS.get(key) or [(-99, 'grin', .2)]; val = {}
    E = [(b[0], EX[b[1]] if isinstance(b[1], str) else b[1], b[2]) for b in B]
    for k in KEYS:
        S = [1.] + [step((t - q[0] - LAG.get(k, 0.)) / q[2]) for q in E[1:]] + [0.]; val[k] = sum(e.get(k, 0.) * (S[i] - S[i + 1]) * (1 + (.08 * ss(.3, 1.4, t - t0) if k in GROW else 0.)) for i, (t0, e, _) in enumerate(E))
    return val
def gaze(key, t, aim):
    """aim(target) → (x left eye, x right eye, y); the eyes jump in about 50 ms"""
    L = LOOK.get(key) or [(0, 'fwd')]; i = max([j for j, l in enumerate(L) if l[0] <= t] or [0]); a = np.array(aim(L[i][1]), float)
    if i: k = ss(0, .055, t - L[i][0]); a = np.array(aim(L[i - 1][1])) * (1 - k) + a * k
    if L[i][1] != 'cam': a *= min(1., .52 / max(math.hypot((a[0] + a[1]) / 2, a[2]), 1e-6))      # he turns his head for more than 30 degrees: no eyes in the corners
    q = math.floor(t / .46 + .3 * h01(math.floor(t * 2.1))); a[:2] += (h01(q + 3) - .5) * .030; a[2] += (h01(q + 9) - .5) * .020; return a
def face(key, t, aim, rate=1.):
    f = expression(key, t); old = expression(key, t - .045)
    for a, b, c in (('smile', 'smirk', .75), ('grin', 'smirk', .5)): f[b] += c * (f[a] - old[a])      # the left corner of his mouth goes first, up and down
    for a, b, k in HA:
        w = k * ss(a - .05, a + .08, t) * (1 - ss(b - .15, b + .05, t))
        if w > 0: q = math.sin(t * 2 * math.pi * 4.6 - .9); f['jaw'] += w * .21 * q; f['cheek'] += w * .08 * q; f['smile'] += w * .05 * q; f['jawX'] = w * .10 * math.sin(t * 9.1); f['squint'] += w * .10 * q; f['nose'] = f.get('nose', 0.) + w * .07 * (1 + q); f['browUpL'] += w * .10 * math.sin(t * 2 * math.pi * 2.3); f['browUpR'] += w * .10 * math.sin(t * 2 * math.pi * 2.3 - 1.1)
    for k, L in PLUS.get(key, []): f[k] = f.get(k, 0.) + track(L, t)
    for i, k in enumerate(('browUpL', 'browUpR', 'smirk', 'smile', 'cheekL', 'cheekR', 'lidL', 'flare')): f[k] = f.get(k, 0.) + wob(t, i + 1, (1.3, 1.1, .8, .7, 1., .9, .9, 1.6)[i]) * (.09, .08, .08, .05, .07, .07, .04, .20)[i]
    f['lidR'] += .04 * wob(t, 7, .9); f['nose'] = f.get('nose', 0.) + .07 * max(wob(t, 11, 1.2), 0.)
    for e, s in (('earL', 21), ('earR', 38)): n = math.floor(t / .9 + s * .37); c = (n + .25 + .5 * h01(n * 3 + s) - s * .37) * .9; f[e] = f.get(e, 0.) + (.18 + .40 * h01(n + s * 5)) * (h01(n * 7 + s) > .45) * math.exp(-((t - c) / .055) ** 2) - .06 * wob(t, s, .8)      # ears flick now and then, never both together
    a, b, y = gaze(key, t, aim); f['gazeX'], f['verge'], f['gazeY'] = (a + b) / 2, .038 * math.tanh((b - a) / 2 / .038), y      # on the Peach or his hand the eyes would really cross; two or three degrees are enough
    for t0, who, hold, *slow in BLINK.get(key, []):
        k = shut(t, t0, hold, rate, *slow)
        if len(who) == 2: f['gazeY'] -= .10 * k      # the eyes dip with the lids
        else: q = 'R' if who == 'L' else 'L'; f['browUp' + q] += .35 * k; f['smirk' if who == 'L' else 'smirkR'] += .12 * k      # a wink: the other brow goes up, the corner of the mouth is pulled along
        for e in who: f['lid' + e] = max(f.get('lid' + e, 0.), k); f['cheek' + e] = f.get('cheek' + e, 0.) + (k * .55 if len(who) == 1 else k * .15); f['browUp' + e] = f.get('browUp' + e, 0.) * (1 - .55 * k)
    p = aim('cam')[2]; f['lift'] = .42 * math.tan(-p) * (.80 if p < 0 else .40) * (1 - min(1.8 * f['frown'], .8)) * (1 - .5 * min(f['blow'] + f['pucker'], 1.))      # seen from below the muzzle turns a smile into a frown, from above it doubles it: the corners are cheated to the lens
    for k in f:
        if k not in ('gazeX', 'gazeY', 'verge', 'tongueX', 'tongueY', 'jawX', 'lift'): f[k] = max(f[k], 0.)
    return f
