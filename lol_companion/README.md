# LoL Companion

League of Legends oynarken ekranın köşesinde duran, Python + PySide6 ile yazılmış yardımcı overlay.
Oyunu oynamaz; yalnızca bilgi gösterir. Bu bir **MVP** sürümüdür (0.1.0).

## Kurulum (Windows 11)

1. [Python 3.12 veya üzerini](https://www.python.org/downloads/) kur.
2. ZIP'i bir klasöre çıkar, `kur.bat` dosyasına çift tıkla (internet gerekir).
3. `baslat.bat` ile aç. Oyun olmadan denemek için `demo.bat`.

Elle: `py -3.12 -m venv .venv`, `.venv\Scripts\pip install -r requirements.txt`,
`.venv\Scripts\python main.py` (`--demo` isteğe bağlı).

**Oyunda Video ayarını "Kenarlıksız" (Borderless) yap.** Tam ekran modunda hiçbir normal pencere oyunun
üstünde görünemez.

İlk açılışta şampiyon/eşya verisi indirilir. Ayarlar, maç geçmişi, önbellek ve `app.log`:
`%LOCALAPPDATA%\LoLCompanion`.

## Kullanım

| Kısayol | İş |
|---|---|
| Ctrl+Shift+H | Göster / gizle |
| Ctrl+Shift+L | Kilitle: tıklamalar oyuna geçer |
| Ctrl+Shift+1 / 2 / 3 / 4 | Q / W / E / R sayacını başlat |

Başlıktan sürükle, sağ alt köşeden boyutlandır, `▁` ile tek satıra küçült. Gizli ya da kilitliyken
bildirim alanındaki simgeden de geri getirebilirsin.

## Neler çalışıyor, veri nereden geliyor

Arayüzde her kartın üstünde kaynağı yazar: **CANLI**, **DATA DRAGON**, **TAHMİN**, **ELLE**.

| Sekme | İçerik | Kaynak |
|---|---|---|
| Maç | KDA, CS, CS/dk, altın, seviye, süre, takımlar, hedefler, koridor rakibiyle fark | Canlı |
| CS | CS otomatik okunur; dakika grafiği, hedefe göre fark, son maçlar (SQLite) | Canlı |
| CS › Son vuruş | Canlı saldırı gücü, kule altı kuralı ve oyundan bağımsız **son vuruş antrenörü** (mini oyun, simülasyon) | Canlı + simülasyon |
| Skill | Kendi Q/W/E/R'ın: seviye ve harcanmamış puan canlı; sayaç elle başlar, süresi yetenek seviyesi ve hızından hesaplanır | Canlı + Data Dragon + elle |
| Build | Eşya, ayakkabı, rün; rakip takıma göre saldırı/savunma seçenekleri | Tahmin (kurallar) |
| Counter | Eşleşme değerlendirmesi, güçlü/zayıf yönler, oyun tarzı; rakibin iki sihirdar büyüsü ve Q/W/E/R temel süreleri | Tahmin + Data Dragon |

Build ve counter önerileri **kazanma oranı istatistiği değildir**. Eşya statları her yamada Data Dragon'dan
yeniden okunur; hangi eşya/rünün kime uyduğu ise `services/knowledge.py` içindeki elle yazılmış
kurallardan gelir. Büyük yamalardan sonra o dosya gözden geçirilmelidir.

## Bilinçli olarak olmayanlar

- **Rakip yetenek, ulti veya sihirdar büyüsü geri sayımı.** Riot rakip bekleme sürelerini takip eden
  araçları yasaklar. Bunun yerine yalnızca sabit temel süreler gösterilir.
- **Oyundaki minyonu işaretleme.** API minyon canını vermez; işaret yalnızca antrenör mini oyununda vardır.
- **Otomatik minyon kesme, tuş veya fare işlemi.** Uygulama oyuna hiçbir girdi göndermez, belleğine ve
  dosyalarına dokunmaz.

## Henüz tamamlanmayanlar ve sınırlar

- **Yapay zekâ modeli yok:** öneriler kural tabanlıdır.
- **Şampiyon seçim ekranı tanınmaz:** Live Client API yalnızca maç içinde çalışır. Maçtan önce şampiyon ve
  rakibi listelerden seç.
- **Kendi yeteneklerin için otomatik sayaç yok:** API yeteneğin kullanıldığı anı bildirmez.
- Yük biriktiren, isabetle kısalan veya dönüşümlü yeteneklerin süresi elle düzeltilmelidir.
- Rün stat parçaları (shard) Data Dragon'da olmadığı için önerilmez.
- API'nin CS değeri oyun ekranına göre gecikebilir veya kademeli artabilir; grafik gelen değeri çizer.
- Uygulama maçın ortasında açılırsa önceki dakikalar "?" görünür, tahmin edilmez.

## Riot kuralları

Yalnızca iki resmî kaynak kullanılır: Live Client Data API (`127.0.0.1:2999`) ve Data Dragon. API anahtarı
gerekmez. Riot'un kuralları değişebilir; uygulamayı başkalarına dağıtmadan önce
[geliştirici portalındaki](https://developer.riotgames.com/) güncel koşulları okuyup ürünü kaydettir.

LoL Companion isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone
officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties
are trademarks or registered trademarks of Riot Games, Inc.

## Geliştirme

```
pip install -r requirements-dev.txt
pytest
```

`services/` veri kaynakları ve öneri kuralları · `analysis/` hesaplar · `database/` SQLite · `ui/` arayüz.
Testler ağ kullanmaz; `tests/fake_ddragon.py` uydurma değerler içerir.
