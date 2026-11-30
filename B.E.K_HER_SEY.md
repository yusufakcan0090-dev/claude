# B.E.K: Uygulamanın her şeyi

**B.E.K** = **B**ul · **E**ditle · **K**aliteyi artır (eski adı: Kesit Stüdyosu)
Sürüm: **1.16.23** · Tarih: 30.11.2026 · Sahibi: Yusuf Akcan (Animeci)

---

## 1. Ne işe yarar?

Kick/YouTube yayınlarından ve videolardan kesit (klip) çıkaran, düzenleyen ve kalitesini yapay zekâ ile artıran Windows masaüstü programı.

| Bölüm | Ne yapar |
|---|---|
| **Bul** | Kick/YouTube yayınlarını listeler, indirir; sesin heyecanlı yerlerinden en iyi anları bulur |
| **Editör** | After Effects tarzı editör: çok klip, katmanlar, keyframe, efektler/geçişler, Türkçe otomatik altyazı, LUT, yüzü kadraja alma, dışa aktarma (dikey/yatay/kare) |
| **Kalite** | Video ve fotoğrafı yapay zekâ ile büyütür, netleştirir, gürültü/blok temizler, yüz düzeltir, FPS artırır |
| **Dönüştür** | Video, ses ve fotoğrafı başka biçimlere çevirir (MP4, MOV, WebM, GIF, MP3, WAV, JPG, PNG, WebP...) |
| **Ayarlar** | Yapay zekâ anahtarı, çıktı klasörü, otomatik güncelleme, donanım koruması, programı paylaşma |
| **Asistan** | Gemini ile sohbet: sayfa açar, kalite artırır, işleri ve son dosyaları gösterir |

---

## 2. Özellikler (ayrıntılı)

### Bul (Klip Bulucu)
- Kick kanal adı ya da link ile yayın/klip listesi (yt-dlp + curl_cffi), YouTube desteği
- İndirme; yt-dlp ffmpeg'i göremezse kendi ffmpeg'ini indirir
- Ses enerjisine göre heyecanlı an tespiti (analyzer.py), anları seçip projeye aktarma

### Editör
- Çok videolu zaman çizelgesi (model.py), katmanlar (yazı, resim, şekil), konum/ölçek/döndürme/opaklık keyframe'leri (anim.py)
- Zamanlı efektler ve geçişler (fxlib.py, canlı önizleme fx.js)
- "🎯 Yüzü bul": YuNet ile yüzü bulup kadrajı ayarlar (face_find.py)
- Dışa aktarma: orijinal çözünürlükte ya da Reels/Shorts biçimlerinde (exporter.py)

### Kalite Artır
- **Büyütme:** 1x / 2x (önerilen) / 3x / 4x / Özel (genişlik × yükseklik). Altında sonuç boyutu ve 4K/2K etiketi yazar
- **Yapay zekâ modelleri (4):** Anime (videoda Real-CUGAN Pro, fotoğrafta Waifu2x CUnet), Gerçek görüntü (UltraSharp), Hızlı (realesr-animevideov3), Yapay zekâsız (klasik)
  - Yapay zekâ gereken büyütmeye göre 2x / 3x / 4x çalışır
- **Anime modeli ek olarak:** çizgi koyulaştırma (Anime4K yöntemi), canlılık + derinlik, daha güçlü netlik
- **Varsayılanlar:** süper örnekleme açık, keskinlik 65, detay 35, gürültü 25, kenar yumuşatma 25, titreme 30
- **Netlik:** süper örnekleme (çizgiler pürüzsüz), keskinlik (kenar maskeli iki katmanlı), detay, gürültü, kenar yumuşatma, titreme giderme, blok/bant temizleme
- **Yüz:** GFPGAN / CodeFormer ile yüz düzeltme
- **Renk:** otomatik renk, parlaklık, kontrast, canlılık, sıcaklık, gamma, gölge/parlak alan, vinyet, gren
- **FPS:** 30/60/90/120/Özel, RIFE v4.26-large ara kare (olmazsa v4.26, v4.25, sonra v4.6; paket araclar/rife-bek-20251129L; yarım iş başladığı modelle biter: durum.json rife_model); sahne geçişi/flaşta karıştırmaz, animede tekrar eden kareleri atlar (eşit hız), parçalar arası 6 kare bindirme, 1500px üstü UHD modu; düşürme de çalışır
- **Çıktı:** kalite (Üst düzey = x265 10-bit / x264 düşük CRF), kayıpsız ara kareler, H.264/H.265, ses temizleme/dengeleme
- **Serbest ayar:** Anime motoru (Otomatik/HFA2k), Gerçek görüntü motoru (UltraSharp/Nomos8k/Siax/LSDIR+), CRF, kodlama hızı, 10-bit, ses kbps, yapay zekâ parça boyutu
- **⭐ Benim ayarlarım:** ayarları isimle kaydet, tek tıkla uygula. Hazır ayarlar kaldırıldı
- Her bölümde **↺ Sıfırla**
- Önce/sonra önizleme, yakınlaştırma (yumuşak; "▦ Piksel" ile piksel görünümü)
- Parça parça işleme: duraklat, iptal; program kapanınca kaldığı yerden devam (durum.json)
- Dosya adı gerçek boyutu gösterir: `video_2K.mp4`, `foto_4K.jpg`

### Donanım koruması (guard.py)
- Ekran kartı sıcaklığını (nvidia-smi) ve okunabiliyorsa işlemci sıcaklığını izler
- **Sessiz** (72°C, aralıklı mola, işlemcinin yarısı), **Dengeli** (80°C, varsayılan), **Tam güç** (86°C); sınır elle 60–90°C ayarlanabilir
- Sınır aşılınca iş donar, soğuyunca kaldığı yerden devam eder
- Ağır işler düşük öncelikte çalışır, bilgisayar donmaz
- Sıcaklık Kalite'de, Ayarlar'da ve sol alttaki göstergede 2 saniyede bir canlı gösterilir

### Diğer
- **Otomatik güncelleme:** 15 dakikada bir GitHub'a bakar; iş yokken, 45 saniye dokunulmamışsa, pencere açık değilse kendisi kurar
- **Süren işler:** sol menünün altında yüzde gösteren halka; tıklayınca iş listesi açılır
- **Paylaşma:** Ayarlar → "Programı paylaş" kurulum linkini kopyalar

---

## 3. Kurulum ve paylaşma
- Kurulum dosyası: `BEK_Kurulum.exe` (~0,9 MB). Link:
  https://github.com/yusufakcan0090-dev/claude/raw/kesit-studyosu/BEK_Kurulum.exe
  Eski link (`KesitStudyosu_Kurulum.exe`) de çalışır.
- Kurulum `%LOCALAPPDATA%\KesitStudyosu` klasörüne Python ortamını, paketleri ve ffmpeg'i kurar. Masaüstüne "B.E.K" kısayolu koyar.
- İmzasız: Windows "Bilinmeyen yayımcı" derse **Ek bilgi → Yine de çalıştır**.
- Yapay zekâ modelleri ilk kullanımda iner (`bin/ai`).
- Elle kurulum: `KUR.bat` → `BASLAT.bat`. Sorun olursa `SORUN_GIDER.bat` (konsollu açar). İndirme bozulursa `GUNCELLE.bat` (yt-dlp günceller).

## 4. Güncelleme gönderme (geliştirici)
1. `app/version.json` → sürümü artır, `notes`'a kısa Türkçe madde ekle
2. `bash kur/derle.sh` → `BEK_Kurulum.exe` + eski adlı kopya (NSIS / makensis gerekir)
3. `git commit` + `git push origin HEAD:kesit-studyosu`
4. Kurulu tüm bilgisayarlar kendisi günceller (updater.py; `veri/`, `.venv/`, `bin/` klasörlerine dokunmaz)

- Depo: `yusufakcan0090-dev/claude`, dal: `kesit-studyosu`
- Ayarlar ve projeler: kurulum klasöründe `veri/`
- Çıktılar: `Videolar\Kesit Studyosu` (Ayarlar'dan değişir)

## 5. Gereksinimler
- Windows 10/11, internet (ilk kurulum, indirme, yapay zekâ modelleri, Gemini)
- NVIDIA ekran kartı önerilir (altyazı + yapay zekâ çok daha hızlı). Kalite yapay zekâsı Vulkan ile AMD/Intel'de de çalışır
- Python paketleri: flask, numpy, curl_cffi, pywebview, flatbuffers, packaging, protobuf, sympy (kurulum ~200 MB). onnxruntime-directml ve opencv gerektiğinde ayrı kurulur
- Dış araçlar: ffmpeg, Real-ESRGAN / Real-CUGAN (ncnn-vulkan), RIFE, ONNX modelleri (GFPGAN, CodeFormer, YuNet, RVM, IS-Net, LaMa)
- Gemini anahtarı (isteğe bağlı): Asistan, otomatik edit, başlık/açıklama, kapak yazısı, kanal yorumu

---

## 6. Dosya yapısı

```
BEK_Kurulum.exe, KesitStudyosu_Kurulum.exe   kurulum dosyaları
KUR.bat, BASLAT.bat, GUNCELLE.bat, SORUN_GIDER.bat, kurulum.py
requirements.txt, requirements-nvidia.txt, README.md, OKU_BENI.txt
kur/   kurulum.nsi (NSIS), arayuz.ps1 (kurulum penceresi), isci.ps1 (kurulum işçisi), derle.sh
app/
  main.py          başlatıcı: pencere "B.E.K", masaüstü kısayolu, simge, görev çubuğu kimliği (Animeci.BEK)
  server.py        Flask sunucusu, tüm /api uçları
  core.py          ayarlar, iş sistemi (Job: duraklat/iptal/ilerleme/ETA), ffmpeg yardımcıları
  updater.py       otomatik güncelleme
  model.py         proje modeli (çok klip zaman çizelgesi)
  enhance.py       Kalite Artır motoru
  face_worker.py   yüz düzeltme işçisi (GFPGAN/CodeFormer)
  guard.py         donanım koruması
  convert.py       Dönüştür
  ai.py            Gemini bağlantısı (akış, model yarışı)
  assistant.py     Asistan ve araçları
  version.json     sürüm ve yenilikler
  ui/
    index.html, style.css
    app.js         ortak: sayfa geçişi, işler, ayarlar, güncelleme
    finder.js      Bul
    editor.js, fx.js   Editör
    kalite.js      Kalite
    donustur.js    Dönüştür
    araclar.js     Araç merkezi + ortak arayüz kiti (KS.ui)
    ai.js          Asistan
    fonts/         kapak yazı tipleri (Anton, Bebas Neue, Montserrat Black, Archivo Black, Bangers, Luckiest Guy, Bowlby One SC, Rubik Mono One)
    logo.png, logo512.png, icon.ico, bek_simge.ico
```

---

## 7. API uçları (server.py)

**Genel:** GET /api/state · GET /api/jobs · POST /api/jobs/<id>/cancel · POST /api/jobs/<id>/pause · GET /api/system · GET /api/version · POST /api/settings · POST /api/restart · POST /api/defaults · POST /api/fixes

**Güncelleme:** GET /api/update/check · POST /api/update/apply



**Kalite:** POST /api/kalite/preview · GET /media/kalite/<key>/<name> · POST /api/kalite/start · GET /api/kalite/yarim · POST /api/kalite/devam · POST /api/kalite/sil · GET /api/kalite/info · GET /media/kalite_src · GET /api/koruma

**Yapay zekâ:** POST /api/ai/test · GET/POST /api/ai/chat · POST /api/ai/stream · POST /api/ai/reset


**Dönüştür:** POST /api/donustur/pick · POST /api/donustur/info · POST /api/donustur

**Dosya/Sistem:** POST /api/open_url · POST /api/reveal · POST /api/play · POST /api/pick_any · POST /api/pick_folder · POST /api/describe · POST /api/upload

---

## 8. Önemli ayarlar (veri/ayarlar)
- `cikti_klasoru`: çıktıların gideceği klasör
- `gemini_key`: yapay zekâ anahtarı
- `oto_guncelle`: otomatik güncelleme (varsayılan açık)
- `kalite_ayar`: son Kalite ayarları
- `kalite_benim`: kayıtlı "Benim ayarlarım"
- `koruma`: {mod: sessiz/dengeli/tam, gpu_limit}
- `vbg_ayar`: son arka plan silme ayarları
- `kanal_son`: son bakılan kanallar
- `tema`, `tur_goruldu`

---

## 9. Sürüm geçmişi (özet)
- **1.12.x:** Görev çubuğu simgesi (AppUserModelID); B.E.K adı ve "bek" logosu, BEK_Kurulum.exe; serbest büyütme (1x–4x/Özel); süper örnekleme; 4 modele inen sade model kartları; hazır ayarlar kaldırıldı; bölüm bölüm sıfırlama; canlı sıcaklık; işler sol menüde halka; FPS düşürme ve dosya adı düzeltmeleri; masaüstü simgesi yenileme
- **1.16.23:** Q.estimate yeniden: yapay zekâ maliyeti = işlenen kare × kaynak MP × modelin kendi ölçeği² × katsayı (4x modeller ultra/gercek/anime/dogal/hifi ve anime_motor=hfa2k: ölçek 4, .19; Real-CUGAN .08; hızlı .02 tahmini) + çıkış karesi × çıkış MP × .012 (fps_ai kapalı FPS artışında ×3) + yüz. 4K üstü + FPS'te ara kareler de yapay zekâdan geçer. Katsayılar kullanıcının ölçümü: 1080p dikey→4K 60 FPS 64 sn: Otomatik ~28 dk, HFA2k ~3,5 sa. 120 dk üstü saat yazılır. HFA2k etiketi 'çok keskin, çok yavaş'
- **1.16.22:** blok (Pikselleşme gider): deblock=strong:block=8 yerine spp=quality=3:qp=8 (_has_filter ile; yoksa eski deblock). Bozuk kaynakla ölçüldü (h264 crf38 / mpeg4 / mjpeg, sahte yapay zekâ + anime son filtreler): PSNR +0.4/+1.5/+2.0 dB (deblock ~+0.1), temizde fark yok denecek kadar. 1080p'de ~25-50 ms/kare. _has_zscale -> _has_filter
- **1.16.21:** rife_first'te (çıktı > 4K + FPS) ilerleme geri gidiyordu: RIFE span .03-.15 sonra yapay zekâ .05'ten başlıyordu (ilk parçada kalan süre şişiyordu). Artık yapay zekâ .15-.55, yüz .55-.7 (rife_first'te); diğer yollar aynı
- **1.16.20:** Parça çıkarmada -ss (f0+a)/sfps 4 haneye yuvarlanınca karenin zamanını geçiyordu: o kare atlanıp fps filtresi sonrakini iki kez yazıyordu (bas>0, önizleme klibi, kayıpsızda her parça başı). Artık -ss 1 ms erken (test: her çıkış karesi doğru kaynak karesi). fps_ai kapalı + yapay zekâ + FPS artırma: eskiden -r ile kare tekrarı; artık yazarken minterpolate (parça sonu OVERLAP kareleriyle, -frames:v ile tam sayıda kare). Klasik tek geçişte de -ss kare zamanı-1 ms. Birleştirmede -shortest kaldırıldı (kopyalanan H.265'te son ~4 kareyi kesiyordu). convert: mp4/mp4_h265/mov/mkv/avi yeniden kodlamada crop ile çift boyut (tek sayılı GIF). 150'ye yakın model/ayar kombinasyonu sahte araçlarla test edildi
- **1.16.19:** RIFE büyük karelerde (8K, <8 GB VRAM) hata vermeden SİYAH ara kare üretiyordu (Comp_1_8K: tek kareler siyah). RIFE_MAX_PIX=4K: çıktı bundan büyükse rife_first (ara kareler kaynak boyutta, sonra yapay zekâ hepsini büyütür). _rife_black: her RIFE çalışmasından sonra 3 ara kare komşularıyla karşılaştırılır; siyahsa sıradaki model, hepsi siyahsa RifeBlack -> parça rife_first ile yeniden. RIFE_V=6. 4K ve altı çıktı birebir aynı (test edildi)
- **1.16.18:** Otomatik güncelleme: Kalite'de bitmiş sonuç (Q.done), oynatma ya da hazırlanan önizleme klibi varken beklemez, yeniden başlatmaz
- **1.16.17:** core.probe: dönme (side_data rotation / rotate etiketi) 90/270'te w,h yer değiştirir; SAR≠1 ise ekran genişliği; VFR (r_frame_rate > avg*1.25) ise ortalamaya en yakın standart FPS; hdr (smpte2084/arib-std-b67). enhance.src_fix: SAR kare yapılır, HDR zscale+tonemap mobius ile SDR'ye (zscale yoksa atlanır); parça çıkarmada fps=sfps (VFR'de kare sayısı doğru), önizleme ve klasik yolda da src_fix; durum.json'a wh (boyut değişirse parçalar yeniden). oynat_cmp orijinale src_fix. Kalite: başka dosya açılınca Q.done temizlenir. Dönüştür: GIF video sayılır (MP4/WEBM/MOV...)
- **1.16.16:** preview(): kare.png ve on.png -pix_fmt rgb24 (10 bit kaynakta rgb48 PNG çıkıyordu, Real-ESRGAN/ncnn bozuk pembe ızgaralı çıktı veriyordu; video yolu JPG olduğu için etkilenmiyordu). Önizleme anahtarına "8bit" eklendi, bozuk önbellek kullanılmaz
- **1.16.15:** Önce/sonra oynatma tek video: /api/oynat_cmp orijinal+sonucu hstack eder (her yarı ≤1920x2160, sonuç FPS'i), arayüz #kqCnv canvas'ta çizgiye göre çizer; iki video senkronu (vidB, hız oynatma) kaldırıldı. Sonda durur, başa sarmaz; ▶ sondaysa baştan oynatır
- **1.16.14:** Önizleme hazırlanırken ▶ iptal etmez (bilgi verir); iptal #kqLoadX "Vazgeç" ya da Esc. Sunucu _KLIP_IS: aynı anahtarla süren iş varsa ona bağlanır. Başka sayfadayken biterse otomatik oynamaz, bildirir
- **1.16.13:** Önizleme videosu: POST /api/kalite/klip {path,t,opts,sure 1-30} -> "onizleme" işi (enhance.process, opts._out_dir=CACHE/klip/<md5>, yarım iş sayılmaz, son 20 saklanır; hazırsa ready). Arayüz: #kqKlipS süre seçici (localStorage bek_klip_sure), ▶ işi başlatır/tekrar basınca iptal, bitince karşılaştırmalı oynar; Q.lastKlip aynı ayar+aralıkta yeniden kullanılır. Q.syncStart: iki video duraklatılıp aynı kareye sarılır (seeked bekler) sonra birlikte başlar (başlangıç, devam, döngü)
- **1.16.12:** Karşılaştırmalı oynatma: sonuç (#kqVid) + orijinal (#kqVidB, clip-path ile çizginin solu) aynı kutuda (Q.layout), bicim=kaynak iken; senkron: seeked/pause ile tam eşitleme, oynarken rAF ile hız ayarı (±%50), >0.6 sn kaymada atlama
- **1.16.11:** Önizleme içi oynatma (#kqVid, Q.togglePlay/stopPlay): ▶, boşluk, ← → kare, Esc; kaydırıcı videoyu sarar; ayar değişince/sayfa değişince durur; bitince sonuç (bas ofsetiyle). POST /api/oynat {path, zorla}: h264/vp9/av1 8-bit doğrudan, hevc önce doğrudan (dene), açılmazsa/ProRes vb. CACHE/oynat/<md5>.mp4 H.264 kopya (≤1920, aynı FPS, 7 gün)
- **1.16.10:** #kqPlay zaman çubuğunun (kq-bar) başında yuvarlak ▶ (kq-playb; sonuç varsa yeşil halka)
- **1.16.9:** Kalite başlığında #kqPlay (Q.playBtn): dosya açıkken "▶ Oynat", iş bitince "▶ Sonucu oynat" (KS.player, önce/sonra)
- **1.16.8:** _fr(): FPS ffmpeg'e tam kesir (90000/1001) verilir -> mp4 time_base 1/90000, kare süresi 1001 (eskiden -framerate 89.9101 -> time_base 1/899101; Topaz 90/1 1/11520). -framerate, -r, minterpolate, fps filtreleri
- **1.16.7:** KS.player(path, src): program içi oynatıcı (/media/kalite_src ile), kare adımı 1/fps, hız, döngü, Önce/Sonra (B, zamanı korur), Esc; açılamazsa /api/play ile dışarıda açar. Kalite sonuçlarına "src" eklendi
- **1.16.6:** FPS Topaz (chf-3) ile ölçülerek eşlendi: DUP=0 (tekrar atlama yok, her kare çifti ara kare, birebir duruşlar duruş), CUT_HARD .36 / CUT_MIN .10 (sahne değişimi kararı 102 geçişin 101inde Topaz ile aynı). Duruş/hareket deseni uyumu %81 -> %99. RIFE_V=5
- **1.16.5:** RIFE v4.26-large varsayılan (TOOLS rife4 model, "yedek" artık liste: v4.26, v4.25). Paket araclar/rife-bek-20251129L (TNTwise deposundan, d133d15 2024-11-18; motor 20250112 ile uyumlu, katmanlar aynı)
- **1.16.4:** FPS: NTSC kaynak FPS tam değeri (30000/1001 vb.); oran limit_denominator(8) ile %0.6 içinde tam orana yuvarlanır (29.97->90 = 3x, 89.91 FPS; ağır çekimde out_fps=tfps/yavas). rife_steps: hatasız (err<.02) en küçük bölme, aralık lo..max(17,min(64,lo*6)); eskiden .25 hata kabul ediliyordu (0.4/0.2/0.4 adım = mikro takılma) ve yüksek katlarda F<gereken -> tekrar kare. CUT_HARD .30->.12, CUT_MIN .10->.05 (farklı çizime sert geçişler eritilmez). Ara JPG: q1 + yuvj444p. yuksek CRF 15->14 (h265 16). RIFE_V=4
- **1.16.3:** rife_plan: salınım (A,A,B,B,A: çapa j ile j+2 aynı, j+1 farklı) bölgelerinde tekrar atlama yok, her kare çapa (sallama efekti 3 kareye yayılıp takılıyordu; Comp 1.mov 29.97→90 ile doğrulandı). Anime 2'şer/3'er yumuşatma aynı
- **1.16.2:** Kalite seçimleri kart görünümü: kq-seg2 = ayrı kart + radyo; 3+ sütunda kq-narrow (radyo yok, ortalı); alt yazısız seçimler ve model kartları da aynı yumuşak seçili stil
- **1.16.1:** Önizleme önbelleği ai.txt ile "yapay zekâ kullanıldı mı" bilgisini saklar (eskiden önbellekten gelince _AI_OK None olduğu için yanlışlıkla "çalışmadı" yazıyordu)
- **1.16.0:** Görünüm "gece mavisi (cam)": style.css sonundaki "v1.16 görünüm" bloğu (!important ile eski AE tarzı griyi ezer; .bg arka planı lacivert-mor gradyan, açık tema invert için backdrop-filter kapalı). Düzen aynı. RIFE v4.26 (araclar/rife-bek-20251129, yedek v4.25/v4.6, _rife_tools)
- **1.15.4:** Ayarlar: sol menü (Genel, Güncelleme, Yapay Zekâ, Donanım, Yardım) + sağda kartlar (st-lay/st-nav/st-pane/st-card); KS.stTab son sekmeyi hatırlar; tüm bölümler render edilir, sadece aktif görünür (id'ler aynı). Otomatik güncelleme anahtar (sw-tog). Sayfa dikey+yatay ortalı
- **1.15.3:** Kurulum küçüldü: requirements = flask, numpy, curl_cffi, pywebview + onnxruntime-directml bağımlılıkları (flatbuffers, packaging, protobuf, sympy; DirectML --no-deps kurulduğu için ŞART). faster-whisper, yt-dlp, deno, requirements-nvidia.txt, transcribe.py, altyazı modeli kaldırıldı. Kurulum adımları 5: ekran kartı, Python, paketler, FFmpeg, kısayol. /api/system gpu = adında NVIDIA geçiyor mu
- **1.15.2:** Kalite'deki Görsel araçları (arka plan/nesne silme) kaldırıldı; Klip Bulucu/Editör/Araçlar arka uç kodu silindi (44 rota, 11 modül + imgtools/img_worker). updater.ESKI_DOSYALAR + cleanup_old(): açılışta sabit listedeki eski app dosyalarını siler (veri/kullanıcı dosyasına dokunmaz). /api/state projects/analyses artık boş liste. requirements.txt bilerek değiştirilmedi (pip tetiklememek için)
- **1.15.1:** version.json: "notes" = sadece son sürümün notları, "gecmis" = [{v, notlar}] (son ~40). updater.check kullanıcının sürümünden yenileri toplar (surumler); pencere sürüm başlıklarıyla gösterir. YENİ SÜRÜMDE: notes'u değiştir + gecmis başına ekle, eskileri notes'a EKLEME
- **1.15.0:** Klip Bulucu, Editör, Araçlar kaldırıldı (finder.js, fx.js, editor.js, araclar.js, araclar.py silindi; index.html sayfaları/menü). Açılış Kalite. Asistan araçları: sayfa_ac, kalite_artir, arka_plan_sil, isler, son_dosyalar. Arka uç modülleri (kick, exporter, model, analyzer, transcribe) dosyada duruyor ama arayüzden erişilmiyor
- **1.14.1:** Q.load yavas/yavas_ses siler; unfinished adında ağır çekim etiketi
- **1.14.0:** Araçlar sayfası (ui/araclar.js, app/araclar.py): Konuşmayı Temizle (deep-filter 0.5.6 tek exe, TOOLS raw; 48k wav, 5 dk parçalar, --compensate-delay --atten-lim-db 12/24/100, tamda --pf), Ağır Çekim (/api/arac/agir → enhance.process yavas=k, out_fps=kaynak, atempo zinciri), Toplu (/api/arac/toplu, _Alt alt-iş ilerleme dilimi; opts Kalite'deki son ayar). İş türü "arac"
- **1.13.22:** ayar kalite_son {path, opts}: Q.remember (600 ms), Q.restore (sayfaya ilk gelişte, dosya yoksa sessiz)
- **1.13.21:** Hazır renk (RENK, RK_KEYS: parlak/kontrast/doygun/sicaklik/gamma/golge/parlak_alan), aç/kapa, Q.rkBefore geri yükler
- **1.13.20:** Kalite grupları varsayılan kapalı; sayfaya her gelişte Q.open={} (KS.go)
- **1.13.19:** .kq-foot #kqFoot'a (kq-main, #kqJob altı) taşınır; iş sürerken gizli
- **1.13.18:** kick._download_ffmpeg yeniden kodlama da job.procs'a bağlı
- **1.13.17:** exporter: OW>4096/OH>2304 → hevc_nvenc/amf/qsv/libx265 (hvc1); transcribe tr_upper; finder trLower
- **1.13.16:** RIFE: çiftler aralık boyuna göre gruplanır (rife_steps), her grup kendi bölmesiyle; 480 karelik partiler; RIFE_V=3 ve codec durum dosyasında (eski parçalar yeniden); web_preview anahtarı mtime içerir
- **1.13.15:** rife_plan: tekrar kontrolü son çapaya göre (küçük gri kareler), 3+ kare aralıkta tüm kareler çapa, hold sadece birebir aynı kare — yavaş harekette donma düzeldi
- **1.13.14:** W>4096 veya H>2304 ise otomatik H.265 (H.264 donanım çözme sınırı); çıktı -color_range tv + scale=out_range=tv
- **1.13.13:** rife_plan F: tüm aralık boylarına ve kaynak fazına göre (Fraction), yuvarlama floor+.5
- **1.13.12:** #kqJob .kq-main içinde, zaman çubuğunun altında yatay
- **1.13.11:** Kalite seg düğmeleri: --c sütun, "Ad · açıklama" iki satır
- **1.13.10:** Kalite kalan süre: parça sürelerinden (pc), aşama uzayınca artmaz
- **1.13.9:** Koruma: ekran kartı kullanım sınırı (koruma.gpu_kullanim, guard._throttle: alt süreçleri saniyenin bir kısmında dondurur)
- **1.13.8:** Devam et / süren işte video Kalite sayfasına yüklenir (job.extra.path, yarim opts)
- **1.13.7:** FPS: RIFE v4.25 (paket: araclar dalı), sahne geçişi, anime tekrar kare, parça geçişi, UHD
- **1.13.6:** Bulunan Anlar sonsuz yenileme hatası, önizleme oynatma, kart düzeni
- **1.13.5:** Araçlar bölümü kaldırıldı
- **1.11.0:** Araçlar (Video Arka Plan Sil, Kapak Stüdyosu, Kanal Analizi), Kalite serbest ayar, Donanım koruması
- **1.10.x:** Dönüştür, otomatik güncelleme, tek dosya kurulum (.exe), Kalite yeniden tasarım, üst düzey kalite (UltraSharp, CUGAN Pro, CodeFormer, kayıpsız, titreme giderme)
- **1.9.x ve öncesi:** Yapay zekâ asistanı, otomatik edit, başlık/açıklama, fotoğraf araçları, Kalite Artır (duraklat/devam), orijinal çözünürlükte dışa aktarma, AE tarzı editör, Kick/YouTube bulucu, Türkçe altyazı

---

## 10. Yeni sohbette devam etmek için prompt

```
B.E.K projesine devam ediyoruz. Bana "çarım 👑" diye hitap et, Türkçe ve kısa konuş.
Depo: yusufakcan0090-dev/claude, dal: kesit-studyosu. Güncel sürüm 1.16.23.
Güncelleme: app/version.json sürüm+not → bash kur/derle.sh → commit → git push origin HEAD:kesit-studyosu (programlar kendisi günceller).
Bilgisayarımdaki klasöre (C:\Users\yusuf\Desktop\KesitStudyosu) dosya yazma; sadece okuyabilirsin.
Dosya yapısı ve özellikler için depodaki B.E.K_HER_SEY.md'yi oku.
Kurallar: "başla" demeden uygulamaya geçme; istemediğim şeyi yapma; hataları kendin bul ve düzelt; göndermeden test et;
After Effects'i bilgisayarımda kontrol etme; telefonuma bildirim gönderme; tasarım güzel ve sade olsun, açıklamalar çok kısa.
```
