import test from "node:test"; import assert from "node:assert/strict"; import { calis } from "./yayinci.js";
const T = Date.parse("2027-01-07T09:30:00Z"), DK = 60000;
function kur(o = {}) {
  const kv = new Map(), c = { yayin: [], kap: 0, bitis: 0 }, st = {};
  const env = { IG_TOKEN: "x", KV: { get: async (k, t) => { const v = kv.get(k); return v === undefined ? null : t === "json" ? JSON.parse(v) : v; }, put: async (k, v) => { kv.set(k, v); } } };
  if (o.jetonsuz) delete env.IG_TOKEN;
  globalThis.fetch = async (a, p = {}) => {
    const u = new URL(a), y = u.pathname.replace("/v27.0/", ""), cev = (j, s = 200) => new Response(JSON.stringify(j), { status: s });
    assert.equal(u.host, "graph.facebook.com");
    if (y === "debug_token") { c.bitis++; return o.bitissiz ? cev({ error: { message: "yok" } }, 400) : cev({ data: { expires_at: 0 } }); }
    if (y === "me/assigned_instagram_accounts") return cev({ data: [{ id: "9", username: "diger" }, { id: "1", username: o.hesap || "asisasansortakip" }] });
    if (y === "1") { c.olcum = (c.olcum || 0) + 1; return o.olcumsuz ? cev({ error: { message: "izin yok" } }, 400) : cev({ followers_count: 12, media_count: 3 }); }
    if (y === "1/media" && p.method === "GET") return cev({ data: [{ id: "r", media_product_type: "REELS", caption: "a" }, { id: "g", media_product_type: "FEED" }] });
    if (y.endsWith("/insights")) return y[0] === "g" ? cev({ error: { message: "yok" } }, 400) : cev({ data: [{ name: "views", values: [{ value: 90 }] }] });
    if (y === "1/media") { const q = Object.fromEntries(new URLSearchParams(p.body)); if (o.bozuk || (o.sarkiYok && q.audio_configuration)) return cev({ error: { message: "bozuk" } }, 400); const id = "k" + ++c.kap; st[id] = { n: q.media_type === "REELS" ? 2 : 0, q }; return cev({ id }); }
    if (y === "1/media_publish") { const id = new URLSearchParams(p.body).get("creation_id"); if (st[id].p) return cev({ error: { message: "zaten" } }, 400); st[id].p = 1; c.yayin.push(st[id].q); if (o.kopuk && !c.koptu) { c.koptu = 1; throw new Error("ağ koptu"); } return cev({ id: "m" }); }
    const s = st[y]; return cev({ status_code: s.p ? "PUBLISHED" : s.n-- > 0 ? "IN_PROGRESS" : "FINISHED" });
  };
  const tur = async (bas, bit) => { let s; for (let t = bas; t <= bit; t += 5) s = await calis(env, "https://k", T + t * DK); return s; };
  const plan = (p) => kv.set("plan", JSON.stringify(p)); const d = (i) => JSON.parse(kv.get("d/" + i) || "null");
  return { env, kv, c, tur, plan, d };
}
const G = (x) => ({ id: "a", at: new Date(T).toISOString(), tur: "IMAGE", dosya: ["a.jpg"], yazi: "y", ...x });
test("saatinden önce yayınlanmaz, saatinde bir kez yayınlanır", async () => { const k = kur(); k.plan([G()]); await k.tur(-60, -5); assert.equal(k.c.yayin.length, 0); await k.tur(0, 120); assert.equal(k.c.yayin.length, 1); assert.equal(k.d("a").asama, "yayinda"); });
test("kaydırmalı: çocuk sırası ve tek yayın", async () => { const k = kur(); k.plan([G({ tur: "CAROUSEL", dosya: ["1.jpg", "2.jpg", "3.jpg"] })]); await k.tur(-30, 60); assert.equal(k.c.yayin.length, 1); assert.equal(k.c.yayin[0].children, "k1,k2,k3"); assert.equal(k.c.yayin[0].caption, "y"); });
test("Reels işlenmesi beklenir", async () => { const k = kur(); k.plan([G({ tur: "REELS", dosya: ["v.mp4"] })]); await k.tur(-30, 60); assert.equal(k.c.yayin.length, 1); assert.equal(k.c.yayin[0].video_url, "https://k/m/v.mp4"); });
test("yayın yanıtı kaybolursa ikinci kez yayınlanmaz", async () => { const k = kur({ kopuk: 1 }); k.plan([G()]); await k.tur(-30, 60); assert.equal(k.c.yayin.length, 1); assert.equal(k.d("a").asama, "yayinda"); });
test("bozuk dosya 4 denemede bırakılır, öbürleri etkilenmez", async () => { const k = kur({ bozuk: 1 }); k.plan([G()]); await k.tur(-30, 120); assert.equal(k.d("a").asama, "birakildi"); assert.equal(k.d("a").deneme, 4); });
test("başka hesabın anahtarıyla yayın yapılmaz", async () => { const k = kur({ hesap: "baska" }); k.plan([G()]); const s = await k.tur(-10, 20); assert.equal(s.durum, "hata"); assert.equal(k.c.kap, 0); });
test("anahtar yokken sessizce bekler; 6 saatten eski gönderi atlanır", async () => { const k = kur({ jetonsuz: 1 }); k.plan([G()]); assert.equal((await k.tur(0, 10)).durum, "anahtar yok"); k.env.IG_TOKEN = "x"; await k.tur(365, 400); assert.equal(k.c.yayin.length, 0); });
test("anahtarın bitişi günde bir okunur; okunamazsa yayın sürer", async () => { const k = kur(); k.plan([]); const s = await k.tur(0, 60); assert.equal(k.c.bitis, 1); assert.equal(s.bitis, "suresiz"); const z = kur({ bitissiz: 1 }); z.plan([G()]); await z.tur(-30, 30); assert.equal(z.c.yayin.length, 1); });
const S = { id: "77", ses: 80, video: 40, dosya: "s.mp4" };
test("şarkılı Reels müziksiz video ve şarkıyla çıkar", async () => { const k = kur(); k.plan([G({ tur: "REELS", dosya: ["v.mp4"], sarki: S })]); await k.tur(-30, 60); assert.equal(k.c.yayin.length, 1); assert.equal(k.c.yayin[0].video_url, "https://k/m/s.mp4"); assert.deepEqual(JSON.parse(k.c.yayin[0].audio_configuration), { audio_id: "77", audio_volume: 80, video_volume: 40 }); });
test("şarkı kabul edilmezse kendi müziğimizle bir kez çıkar", async () => { const k = kur({ sarkiYok: 1 }); k.plan([G({ tur: "REELS", dosya: ["v.mp4"], sarki: S })]); await k.tur(-30, 60); assert.equal(k.c.yayin.length, 1); assert.equal(k.c.yayin[0].video_url, "https://k/m/v.mp4"); assert.equal(k.c.yayin[0].audio_configuration, undefined); });
test("deneme kabı yayınlanmaz ve bir kez hazırlanır", async () => { const k = kur(); k.plan([]); k.kv.set("ara", JSON.stringify({ no: 1, sorgular: [], dene: { tur: "REELS", dosya: ["v.mp4"], yazi: "y", sarki: S } })); await k.tur(0, 60); assert.equal(k.c.kap, 1); assert.equal(k.c.yayin.length, 0); assert.equal(JSON.parse(k.kv.get("ara-sonuc")).kapDurum, "FINISHED"); });
test("ölçüm günde bir okunur, hatası yayını durdurmaz", async () => { const k = kur(); k.plan([]); await k.tur(0, 60); const o = JSON.parse(k.kv.get("olcum")).gunler["2027-01-07"]; assert.equal(k.c.olcum, 1); assert.equal(o.takipci, 12); assert.equal(o.medya[0].views, 90); assert.equal(o.medya[1].hata, "yok"); assert.equal(k.c.kap, 0); const z = kur({ olcumsuz: 1 }); z.plan([G()]); await z.tur(-60, 30); assert.equal(z.c.olcum, 1); assert.equal(z.c.yayin.length, 1); });
