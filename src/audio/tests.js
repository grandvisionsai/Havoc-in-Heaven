// Single-instrument renders for analysis (tuning, envelopes, spectra).
import * as I from './instruments.js';
import { curve } from './dsp.js';
import { flute, section } from './players.js';
export const insts = () => ({
  pipa50: I.pipa(50, { dur: 1.5 }), pipa69: I.pipa(69, { dur: 1.2 }), pipa81: I.pipa(81, { dur: 1 }), pipaTrem: I.pipa(74, { trem: 15, dur: 1 }),
  zheng50: I.zheng(50), zheng69: I.zheng(69), zheng86: I.zheng(86), spicc50: I.spicc(50), spicc74: I.spicc(74),
  tkO: I.taiko('o', 1), tkC: I.taiko('c', 1), tkN: I.taiko('n', 1), shime: I.shime(1), ka: I.ka(1), block: I.block(74), paigu: I.paigu(50),
  xiaoluo: I.xiaoluo(1), daluo: I.daluo(1), bo: I.bo(.45), tamtam: I.tamtam({ dur: 7 }), bell50: I.bell(50), clang69: I.clang(69), chime86: I.chime(86),
  dizi: I.line('dizi', [{ t: 0, d: .7, m: 74, v: 1 }, { t: .75, d: .7, m: 81, v: .9, grace: [2] }, { t: 1.5, d: 1, m: 78, v: .9 }]), erhu: I.line('erhu', [{ t: 0, d: .74, m: 62, v: 1 }, { t: .75, d: .74, m: 69, v: .9 }, { t: 1.5, d: 1, m: 66, v: .9 }]),
  boom: I.boom({}), thunder: I.thunder({}), spear: I.spearBurst(0), groan: I.groan({ dur: 2, pitch: [[0, 26], [2, 33]], amp: [[0, 0], [.3, 1], [2, 0]], vowel: [[0, 0], [2, 1]] }), whoosh: I.whoosh({}), shep: I.shepard({ dur: 2, amp: [[0, .1], [2, 1]] }), embers: I.embers(2, () => 80),
});
const ph = (u = .25, m = 62) => [[0, 0, 3], [3, 7, 3], [6, 9, 1], [7, 7, 1], [8, 4, 3], [11, 0, 1], [12, 2, 4]].map(([s, d, l], i) => ({ t: s * u, d: l * u * .97, m: m + d, v: [.86, 1, .68, .62, .94, .66, .9][i] }));
export const v2 = () => ({
  pipa62: I.pipa(62, { dur: 1.5 }), pipa74: I.pipa(74, { dur: 1.2 }), pipa86: I.pipa(86, { dur: 1 }), pipaTrem: I.pipa(74, { trem: 14.5, dur: 1 }), zheng50: I.zheng(50), zheng69: I.zheng(69), pizz43: I.pizz(43), spicc50: I.spicc(50), spicc74: I.spicc(74),
  horn62: section('horn', [{ t: 0, d: 1.2, m: 62, v: 1 }]), trumpet74: section('horn', [{ t: 0, d: 1.2, m: 74, v: 1 }], { n: 3, bright: 1.1 }), violins74: section('str', [{ t: 0, d: 1.2, m: 74, v: 1 }], { n: 9, cut: 4600 }), strings50: section('str', [{ t: 0, d: 1.2, m: 50, v: 1 }], { n: 5, cut: 2400 }), choirAh66: section('choir', [{ t: 0, d: 1.6, m: 66, v: 1 }]), choirOo50: section('choir', [{ t: 0, d: 1.6, m: 50, v: 1 }], { vowel: 'oo' }),
  dizi74: flute([{ t: 0, d: 1.2, m: 74, v: 1 }]), dizi88: flute([{ t: 0, d: 1.2, m: 88, v: 1 }]), xiao74: flute([{ t: 0, d: 1.6, m: 74, v: 1 }], { kind: 'xiao' }), hornPhrase: section('horn', ph()), choirPhrase: section('choir', ph(.25, 74)), violinPhrase: section('str', ph(.25, 74), { n: 9, cut: 4600 }), xiaoPhrase: flute(ph(.25, 74), { kind: 'xiao' }), diziPhrase: flute(ph(.125, 74)),
  tkG: I.taiko('g', 1), tkO: I.taiko('o', 1), tkC: I.taiko('c', 1), tkN: I.taiko('n', 1), tkM: I.taiko('m', 1), shime: I.shime(1), gong: I.gong(38), glint: I.glint(93), flyby: I.flyby({ dur: 1.7 }), spray: I.spray({}), whirl: I.whirl({}), heavy: I.heavyAir({}),
});