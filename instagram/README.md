# Instagram yayıncısı

Cloudflare Worker. Her 5 dakikada bir plana bakar, saati gelen gönderiyi resmî Instagram API'siyle yayınlar. Ücretli aracı hizmet kullanmaz.

- `yayinci.js`: program. `yayinci.test.mjs`: testler (`node --test instagram/yayinci.test.mjs`).
- Plan, görseller ve durumlar Cloudflare KV'de durur (`plan`, `m/<dosya>`, `d/<id>`).
- Erişim anahtarı `IG_TOKEN` adlı gizli değişkendir. Hesap sahibi Cloudflare panelinden kendisi girer; depoya yazılmaz. Meta'nın "Instagram API with Unified Login" yöntemiyle alınır; süresiz seçilmelidir. `/durum` bitiş tarihini gösterir.
- Saatinden 6 saatten fazla geciken gönderi atlanır. Yanıt kaybolursa aynı gönderi ikinci kez yayınlanmaz.
- Günde bir kez takipçi sayısını ve son 20 gönderinin izlenme, erişim, kaydetme, paylaşma sayılarını okuyup `olcum` kaydına yazar.
- `/durum` adresi son çalışma zamanını ve bekleyen gönderi sayısını gösterir.
- Reels'e `sarki` alanıyla Instagram şarkısı eklenebilir. Şarkı kabul edilmezse gönderi kendi müziğimizle çıkar. 2 Ocak 2027'de canlı hesapta ilk şarkılı Reels yayınlandı.
