// Halatlı (sürtünme tahrikli), dişlisiz, 1:1 askılı, makine daireli asansörün fizik modeli. Birimler SI.
// Filmdeki bütün hareketler buradan okunur; hiçbir parça elle canlandırılmaz.
export const G = 9.81;
export const M = {
  Q: 630, load: 625, P: 950, balance: .5,          // anma yükü, test yükü (25x25 kg), boş kabin + iskelet, dengeleme oranı
  v: 1.6, a: .7, j: .9, H: 16, floor: 3.2, stops: 6,
  r: .2, rope: .01, ropes: 5, ropeKg: .35,          // kasnak yarıçapı (halat ekseni), halat çapı/adedi/metre ağırlığı
  sheave: [-.2, 21.25], defl: [-.8, 20.45],         // [z, y] tahrik kasnağı ve saptırma makarası
  groove: { beta: 95 * Math.PI / 180, gamma: 30 * Math.PI / 180, mu: .1 },
  govR: .1, trip: 2.0, delay: .06, grip: .6 * G,    // regülatör: çap 200 mm, atma hızı; fren bloğu gecikmesi ve ivmesi
};
export const CW = M.P + M.balance * M.Q;            // karşı ağırlık = 1265 kg
export const wrap = (() => { const dz = M.defl[0] - M.sheave[0], dy = M.defl[1] - M.sheave[1], l = Math.hypot(dz, dy); return Math.atan2(-dz / l, dy / l); })();
export const spanLen = Math.hypot(M.defl[0] - M.sheave[0], M.defl[1] - M.sheave[1]);

// Sarsıntı (jerk) sınırlı S-eğrisi: 7 evre
const tj = M.a / M.j, ta = M.v / M.a - tj;          // ivme rampası, sabit ivme
const dAcc = M.v * (2 * tj + ta) / 2, tc = (M.H - 2 * dAcc) / M.v;
const SEG = [[tj, M.j], [ta, 0], [tj, -M.j], [tc, 0], [tj, -M.j], [ta, 0], [tj, M.j]];
export const TRIP = SEG.reduce((s, x) => s + x[0], 0);
export function motion(t) {
  let y = 0, v = 0, a = 0; t = Math.min(Math.max(t, 0), TRIP);
  for (const [d, j] of SEG) { const k = Math.min(t, d); y += v * k + a * k * k / 2 + j * k ** 3 / 6; v += a * k + j * k * k / 2; a += j * k; t -= k; if (t <= 0) break; }
  return { y, v, a };
}
// Halat kuvvetleri, motor momenti, tahrik yeteneği (EN 81-50 yaklaşımı, f·α)
const { beta: B, gamma: Y, mu } = M.groove;
export const fric = mu * 4 * (Math.cos(Y / 2) - Math.sin(B / 2)) / (Math.PI - B - Y - Math.sin(B) + Math.sin(Y));
export const tractionLimit = Math.exp(fric * wrap);
export function forces({ y, a }, load = M.load) {
  const lin = M.ropes * M.ropeKg, up = M.sheave[1] - 2.6;
  const car = (M.P + load + lin * (up - y)) * (G + a), cw = (CW + lin * (up - (M.H - y) - 1.9)) * (G - a);
  const torque = (car - cw) * M.r; return { car, cw, torque, ratio: Math.max(car, cw) / Math.min(car, cw) };
}
// Askı kaybı testi: serbest düşme -> regülatör atar -> kaymalı güvenlik tertibatı frenler
const t1 = M.trip / G, t2 = t1 + M.delay, v2 = G * t2, y2 = G * t2 * t2 / 2, t3 = t2 + v2 / M.grip;
export const TEST = { trip: t1, grip: t2, stop: t3, vmax: v2, dist: y2 + v2 * v2 / (2 * M.grip) };
export function drop(t) {
  if (t <= 0) return { s: 0, v: 0, a: 0 };
  if (t < t2) return { s: G * t * t / 2, v: G * t, a: -G };
  const k = Math.min(t, t3) - t2; return { s: y2 + v2 * k - M.grip * k * k / 2, v: v2 - M.grip * k, a: t < t3 ? M.grip : 0 };
}
// Karşı ağırlık aynı anda kendi tamponuna iner (boşluk 0,2 m, sonra tampon sönümler)
export const cwDrop = (t) => { if (t <= 0) return 0; const f = G * t * t / 2; if (f < .2) return f; const t0 = Math.sqrt(.4 / G); return .2 + .1 * (1 - Math.exp(-(t - t0) * G * t0 / .1)); };
// Esnek kablo: boyu sabit U ilmeği. Kabin y kadar çıkınca ilmek y/2 çıkar.
export const CABLE = { wall: 9, R: .2, L: 11.93 };
export const cableLoop = (carY) => (CABLE.wall + carY - .3 + Math.PI * CABLE.R - CABLE.L) / 2;
