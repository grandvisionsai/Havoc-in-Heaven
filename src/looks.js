// Lighting / atmosphere presets ("looks"). Every numeric or colour field can be lerped with mixLook().
import * as THREE from 'three';
const C = (r, g, b) => new THREE.Vector3(r, g, b);          // linear HDR colour
const D = (azDeg, elDeg) => { const a = azDeg * Math.PI / 180, e = elDeg * Math.PI / 180; return new THREE.Vector3(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e)); };
// azimuth: 0 = +Z, 90 = +X, 180 = -Z

const base = {
  sunDir: D(160, 13), sunCol: C(9.5, 5.6, 2.4), sunSize: .021,
  zenith: C(.014, .060, .20), mid: C(.085, .155, .29), horizon: C(.95, .43, .14), ground: C(.20, .13, .13), glow: C(1.35, .58, .16),
  glowPow: 15, horizonPow: 9.0, cirrus: .60, skyGain: 1, stars: 0,
  jinSun: 1, jinGlow: 1.9, // Jindouyun: response to the sun, inner golden light
  // fog
  fogCol: C(.23, .20, .26), fogSun: C(1.10, .55, .20), fogDen: .000030, fogH: 900, fogBase: 0, fogMax: .97,
  // cloud sea (metres)
  cBase: -520, cTop: 200, cScale: 1900, cCover: .66, cDens: .046, cErode: .86, cSoft: 260, cAmb: 1, cSun: .62, cPowder: .62, cTint: C(1, .985, .97), cAmbT: C(.42, .40, .66), cAmbB: C(.16, .10, .24),
  cWallX: 0, cWallZ: 0, cWallR0: 4000, cWallR1: 9000, cWallH: 0,
  deckLo: 5000, deckHi: 6000, deck: 0, deckScale: 5200,
  // world light rig
  key: C(5.2, 3.5, 1.8), env: 1.0,
  // hero light rig (separate scene, lit like an actor)
  hKeyDir: D(35, 28), hKey: C(4.2, 3.2, 2.1), hRim: C(10, 5.8, 2.2), hRim2: C(1.3, 2.3, 4.2), hFill: C(.42, .36, .36), hEnv: 1.1,
  // grade
  exposure: 1.0, contrast: 1.14, sat: 1.14, bloom: .075, bloomThr: 1.0, streak: .10, rays: .34, vignette: .40, ca: .0012, grain: .022, clarity: .16, sharp: .16,
  lift: C(0, 0, 0), gain: C(1, 1, 1), shadowTint: C(.90, .97, 1.13), highTint: C(1.06, 1.0, .92),
};

const mk = (o) => ({ ...base, ...o });

export const LOOKS = {
  // Act 1 – golden hour over the endless cloud sea
  dawn: mk({}),
  // Act 2 – radiant celestial morning, turquoise sky against white jade & gold
  heaven: mk({
    sunDir: D(146, 24), sunCol: C(9.6, 6.6, 3.5), zenith: C(.010, .080, .25), mid: C(.075, .235, .39), horizon: C(.92, .58, .28), glow: C(1.15, .58, .20), ground: C(.24, .21, .20),
    horizonPow: 7.5, glowPow: 14, cirrus: .34, fogCol: C(.27, .39, .57), fogSun: C(1.25, .70, .28), fogDen: .000066, fogH: 1500, contrast: 1.20, sat: 1.18,
    cSun: .66, cTint: C(1, 1, 1), cAmbT: C(.36, .48, .80), cAmbB: C(.13, .17, .33), key: C(6.2, 4.3, 2.3), hKeyDir: D(30, 38), hKey: C(4.6, 3.8, 2.7), hRim: C(9, 6.4, 3.4),
  }),
  // Act 3 – thunderheads swallow the light, gold slit at the horizon
  storm: mk({
    sunDir: D(155, 8), sunCol: C(8.0, 3.2, 1.05), zenith: C(.008, .014, .036), mid: C(.024, .036, .080), horizon: C(.50, .17, .055), glow: C(.95, .29, .07), ground: C(.02, .02, .035),
    jinSun: .60, jinGlow: 2.4, glowPow: 7, horizonPow: 8.5, cirrus: .25, fogCol: C(.022, .032, .070), fogSun: C(.45, .16, .055), fogDen: .000095, fogH: 1900,
    cCover: .74, cTop: 280, cSun: .60, cTint: C(.90, .92, 1.0), cDens: .046, cAmbT: C(.085, .125, .27), cAmbB: C(.030, .034, .085),
    cWallH: 1500, cWallR0: 6000, cWallR1: 17000, deck: .85, deckLo: 3600, deckHi: 5200,
    key: C(3.2, 1.6, .75), env: .8, hKeyDir: D(25, 30), hKey: C(3.2, 2.1, 1.3), hRim: C(11, 5.0, 1.7), hRim2: C(1.3, 2.4, 5.4), hFill: C(.16, .19, .30), hEnv: .9,
    exposure: 1.12, shadowTint: C(.84, .96, 1.20), sat: 1.14,
  }),
  // Act 4 – sunset above the storm
  sunset: mk({
    sunDir: D(180, 6.0), sunCol: C(11, 4.2, 1.3), sunSize: .034, zenith: C(.014, .022, .110), mid: C(.085, .042, .155), horizon: C(1.0, .25, .065), glow: C(1.55, .42, .085), ground: C(.085, .035, .075),
    jinSun: .70, jinGlow: 1.9, glowPow: 13, horizonPow: 8.0, cirrus: .85, fogCol: C(.115, .066, .155), fogSun: C(1.02, .32, .09), fogDen: .000028, fogH: 1300, stars: .8,
    cCover: .66, cTop: 420, cSun: .60, cTint: C(1, .95, .98), cAmbT: C(.30, .20, .56), cAmbB: C(.12, .055, .22), key: C(5.2, 2.3, .95), hKeyDir: D(20, 26), hKey: C(3.8, 2.4, 1.5), hRim: C(13, 5.2, 1.6), hRim2: C(1.6, 1.5, 4.2), hFill: C(.32, .22, .34),
    shadowTint: C(.94, .92, 1.16),
  }),
  // Act 4b/5 – the Heavenly Realm, serene gold light pouring through
  realm: mk({
    sunDir: D(180, 13), sunCol: C(11, 6.4, 2.7), sunSize: .030, zenith: C(.009, .055, .19), mid: C(.050, .150, .27), horizon: C(.98, .48, .16), glow: C(1.45, .66, .19), ground: C(.15, .13, .14),
    glowPow: 15, horizonPow: 8.5, cirrus: .62, fogCol: C(.17, .22, .27), fogSun: C(1.10, .60, .23), fogDen: .000040, fogH: 1500, fogBase: -2500,
    cCover: .62, cTop: 420, cAmbT: C(.40, .44, .68), cAmbB: C(.15, .13, .26), key: C(5.8, 3.7, 1.9), hKeyDir: D(25, 30), hKey: C(4.3, 3.2, 2.1), hRim: C(12, 6.8, 2.4), hRim2: C(1.5, 2.4, 4.0),
  }),
};

export function mixLook(a, b, k) {
  const o = {};
  for (const key in a) {
    const x = a[key], y = b[key];
    o[key] = x && x.isVector3 ? (/Dir$/.test(key) ? x.clone().lerp(y, k).normalize() : x.clone().lerp(y, k)) : x + (y - x) * k;
  }
  return o;
}
export const look = (name, over = {}) => ({ ...LOOKS[name], ...over });
export { C as rgb, D as dir };
