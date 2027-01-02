// Instagram yayıncısı (Cloudflare Worker). Dış hizmet yok: resmî Instagram API'si + KV.
// KV: "plan" = [{id, at (ISO, UTC), tur: IMAGE|CAROUSEL|REELS, dosya: [..], yazi, kapak?, sarki?}]
//     sarki = {id, ses, video, dosya}: Instagram şarkısı, ses düzeyleri (1-100) ve müziksiz video. Kabul edilmezse dosya[0] (kendi müziğimiz) çıkar.
//     "ara" = {no, sorgular, dene?} isteği bir kez çalışır, sonucu "ara-sonuc"a yazılır (yayın yapmaz), "m/<dosya>" = görsel/video,
//     "olcum" = günlük takipçi ve gönderi sonuçları,
//     "d/<id>" = gönderi durumu, "bitis" = erişim anahtarının bitiş tarihi, "saglik" = son çalışma bilgisi.
// Gizli değişken: IG_TOKEN (hesap sahibi Cloudflare panelinden kendisi girer).
const API = "https://graph.facebook.com/v27.0/";
const HESAP = "asisasansortakip";
const DK = 60000, HAZIRLIK = 30 * DK, GECIKME = 6 * 60 * DK, EN_COK = 4;
const TIP = { jpg: "image/jpeg", mp4: "video/mp4" };

async function ig(yol, veri, jeton, yontem) {
  const p = new URLSearchParams(veri || {});
  const ayar = { method: yontem || "GET", headers: { Authorization: "Bearer " + jeton }, signal: AbortSignal.timeout(25000) };
  let adres = API + yol;
  if (ayar.method === "POST") ayar.body = p; else if ([...p].length) adres += "?" + p;
  const r = await fetch(adres, ayar), j = await r.json().catch(() => ({}));
  if (!r.ok || j.error) throw new Error((j.error && (j.error.error_user_msg || j.error.message)) || "HTTP " + r.status);
  return j;
}

// Anahtarın bitiş tarihini günde bir okur (0 = süresiz). Yalnız bilgi amaçlıdır; okunamazsa yayın sürer.
async function bitisOku(env, jeton, simdi) {
  const b = (await env.KV.get("bitis", "json")) || {};
  if (simdi - (b.bakildi || 0) < 24 * 60 * DK) return b.deger;
  let deger = null;
  try { const d = (await ig("debug_token", { input_token: jeton }, jeton)).data || {}; if (typeof d.expires_at === "number") deger = d.expires_at ? new Date(d.expires_at * 1000).toISOString() : "suresiz"; }
  catch (e) { /* bilinmiyor */ }
  await env.KV.put("bitis", JSON.stringify({ bakildi: simdi, deger }));
  return deger;
}

async function kapHazirla(g, kok, hesapId, jeton, sarkisiz) {
  const url = (f) => kok + "/m/" + encodeURIComponent(f);
  if (g.tur === "CAROUSEL") {
    const c = [];
    for (const f of g.dosya) c.push((await ig(hesapId + "/media", { image_url: url(f), is_carousel_item: "true" }, jeton, "POST")).id);
    return { cocuk: c };
  }
  let v = { image_url: url(g.dosya[0]), caption: g.yazi };
  if (g.tur === "REELS") {
    const sarki = sarkisiz ? null : g.sarki;
    v = { media_type: "REELS", video_url: url(sarki ? sarki.dosya : g.dosya[0]), caption: g.yazi, share_to_feed: "true", thumb_offset: String(g.kapak || 1000) };
    if (sarki) v.audio_configuration = JSON.stringify({ audio_id: sarki.id, audio_volume: sarki.ses, video_volume: sarki.video });
  }
  return { kap: (await ig(hesapId + "/media", v, jeton, "POST")).id };
}

// Tek gönderiyi bir adım ilerletir. Durum her adımdan ÖNCE yazılır; yayın çağrısı yarıda kalırsa kabın
// Instagram'daki durumuna bakılır (bir kap yalnız bir kez yayınlanabilir) — çift gönderi olmaz.
async function adim(g, d, env, kok, hesapId, jeton, simdi) {
  const yaz = (x) => { Object.assign(d, x); return env.KV.put("d/" + g.id, JSON.stringify(d)); };
  if (!d.kap && !d.cocuk) return yaz({ ...(await kapHazirla(g, kok, hesapId, jeton, d.sarkisiz)), asama: "hazirlaniyor", kapZamani: simdi });
  if (!d.kap) {
    for (const c of d.cocuk) {
      const s = (await ig(c, { fields: "status_code" }, jeton)).status_code;
      if (s === "ERROR" || s === "EXPIRED") { await yaz({ cocuk: null }); throw new Error("Görsel işlenemedi: " + s); }
      if (s !== "FINISHED") return;
    }
    return yaz({ kap: (await ig(hesapId + "/media", { media_type: "CAROUSEL", children: d.cocuk.join(","), caption: g.yazi }, jeton, "POST")).id });
  }
  const s = (await ig(d.kap, { fields: "status_code" }, jeton)).status_code;
  if (s === "PUBLISHED") return yaz({ asama: "yayinda", yayin: d.yayin || simdi });
  if (s === "ERROR" || s === "EXPIRED") { await yaz({ kap: null, cocuk: null }); throw new Error("Dosya işlenemedi: " + s); }
  if (s !== "FINISHED" || simdi < Date.parse(g.at)) return;
  await yaz({ asama: "yayinlaniyor", yayin: simdi });
  const r = await ig(hesapId + "/media_publish", { creation_id: d.kap }, jeton, "POST");
  await yaz({ asama: "yayinda", mediaId: r.id, hata: null });
}

// Şarkı araması ve (istenirse) yayınlanmayan deneme kabı.
async function ara(env, kok, hesapId, jeton) {
  const i = await env.KV.get("ara", "json"); if (!i) return;
  const s = (await env.KV.get("ara-sonuc", "json")) || {};
  if (s.no !== i.no) {
    const c = { no: i.no, bulunan: {} };
    for (const q of i.sorgular || []) {
      try { c.bulunan[q] = ((await ig("ig_audio", { audio_type: "music", user_id: hesapId, ...(q ? { search_query: q } : {}) }, jeton)).audio || []).slice(0, 25).map((x) => ({ id: x.audio_id, ad: x.title, kim: x.display_artist, sure: x.duration_in_ms, reklam: x.is_ads_eligible, dinle: x.download_url })); }
      catch (e) { c.bulunan[q] = String(e.message || e).slice(0, 300); }
    }
    if (i.dene) { try { c.kap = (await kapHazirla(i.dene, kok, hesapId, jeton)).kap; } catch (e) { c.kapHata = String(e.message || e).slice(0, 300); } }
    await env.KV.put("ara-sonuc", JSON.stringify(c));
  } else if (s.kap && s.kapDurum !== "FINISHED" && s.kapDurum !== "ERROR") {
    const r = await ig(s.kap, { fields: "status_code,status" }, jeton);
    await env.KV.put("ara-sonuc", JSON.stringify({ ...s, kapDurum: r.status_code, kapAciklama: r.status }));
  }
}

// Günde bir kez: takipçi sayısı ve son 20 gönderinin sonuçları (yalnız okur). "olcum" = {bakildi, gunler: {tarih: {takipci, medya}}}, son 60 gün.
async function olc(env, hesapId, jeton, simdi) {
  const o = (await env.KV.get("olcum", "json")) || { gunler: {} };
  if (simdi - (o.bakildi || 0) < 23 * 60 * DK) return;
  o.bakildi = simdi; await env.KV.put("olcum", JSON.stringify(o)); // hata olsa da günde bir dener
  const h = await ig(hesapId, { fields: "followers_count,media_count" }, jeton);
  const l = (await ig(hesapId + "/media", { fields: "id,caption,timestamp,media_product_type,permalink,like_count,comments_count", limit: "20" }, jeton)).data || [];
  const medya = [];
  for (const m of l) {
    const reels = m.media_product_type === "REELS", x = { id: m.id, at: m.timestamp, tur: m.media_product_type, yazi: (m.caption || "").slice(0, 60), link: m.permalink, begeni: m.like_count, yorum: m.comments_count };
    try { for (const k of (await ig(m.id + "/insights", { metric: "views,reach,saved,shares" + (reels ? ",ig_reels_avg_watch_time" : "") }, jeton)).data || []) x[k.name] = k.values && k.values[0] && k.values[0].value; }
    catch (e) { x.hata = String(e.message || e).slice(0, 200); }
    medya.push(x);
  }
  o.gunler[new Date(simdi).toISOString().slice(0, 10)] = { takipci: h.followers_count, gonderi: h.media_count, medya };
  for (const g of Object.keys(o.gunler).sort().slice(0, -60)) delete o.gunler[g];
  await env.KV.put("olcum", JSON.stringify(o));
}

export async function calis(env, kok, simdi) {
  const saglik = { son: new Date(simdi).toISOString() };
  try {
    const jeton = (env.IG_TOKEN || "").trim();
    if (!jeton) { saglik.durum = "anahtar yok"; return saglik; }
    const plan = (await env.KV.get("plan", "json")) || [];
    const sirada = plan.filter((g) => { const t = Date.parse(g.at); return t - simdi <= HAZIRLIK && simdi - t <= GECIKME; });
    const hesaplar = (await ig("me/assigned_instagram_accounts", { fields: "id,username" }, jeton)).data || [];
    const ben = hesaplar.find((h) => h.username === HESAP);
    if (!ben) throw new Error("Anahtar " + HESAP + " hesabına ait değil");
    saglik.bitis = await bitisOku(env, jeton, simdi);
    saglik.durum = "calisiyor";
    try { await ara(env, kok, ben.id, jeton); } catch (e) { /* arama yayını durdurmaz */ }
    if (!sirada.length) try { await olc(env, ben.id, jeton, simdi); } catch (e) { saglik.olcum = String(e.message || e).slice(0, 200); }
    for (const g of sirada) {
      const d = (await env.KV.get("d/" + g.id, "json")) || { deneme: 0 };
      if (d.asama === "yayinda" || d.asama === "birakildi") continue;
      try { await adim(g, d, env, kok, ben.id, jeton, simdi); }
      catch (e) {
        d.hata = String(e.message || e).slice(0, 300); d.deneme = (d.deneme || 0) + 1;
        if (g.sarki && !d.kap) d.sarkisiz = true; // şarkı kabul edilmediyse kendi müziğimizle sürer
        // "yayinlaniyor" iken bırakılmaz: sonraki turda kabın gerçek durumu okunur
        if (d.deneme >= EN_COK && d.asama !== "yayinlaniyor") d.asama = "birakildi";
        await env.KV.put("d/" + g.id, JSON.stringify(d)); saglik.hata = g.id + ": " + d.hata;
      }
    }
  } catch (e) { saglik.durum = "hata"; saglik.hata = String(e.message || e).slice(0, 300); }
  finally { await env.KV.put("saglik", JSON.stringify(saglik)); }
  return saglik;
}

export default {
  async scheduled(o, env) { await calis(env, env.KOK, o.scheduledTime || Date.now()); },
  async fetch(istek, env) {
    const u = new URL(istek.url);
    if (istek.method !== "GET" && istek.method !== "HEAD") return new Response("", { status: 405 });
    if (u.pathname.startsWith("/m/")) {
      const ad = decodeURIComponent(u.pathname.slice(3)), tip = TIP[ad.split(".").pop()];
      if (!tip || !/^[\w.-]+$/.test(ad)) return new Response("", { status: 404 });
      const v = await env.KV.get("m/" + ad, "arrayBuffer");
      if (!v) return new Response("", { status: 404 });
      return new Response(istek.method === "HEAD" ? null : v, { headers: { "Content-Type": tip, "Content-Length": String(v.byteLength), "Cache-Control": "public, max-age=3600" } });
    }
    if (u.pathname === "/durum") {
      const s = (await env.KV.get("saglik", "json")) || {}, plan = (await env.KV.get("plan", "json")) || [];
      const bekleyen = plan.filter((g) => Date.parse(g.at) > Date.now());
      return Response.json({ durum: s.durum || "henuz calismadi", son: s.son, hata: !!s.hata, bitis: s.bitis, bekleyen: bekleyen.length, siradaki: bekleyen[0] && bekleyen[0].at });
    }
    return new Response("", { status: 404 });
  },
};
