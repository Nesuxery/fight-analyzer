# Proje notları: önemli kararlar ve kalan işler

Son güncelleme: 16 Aralık 2026 (v2 Bölüm 5b onaylandı ve yeniden gizleme düzeltildi; sıradaki (c),
notlar "(c) için notlar"da; ayrıntı "Sonuç deneyimi (v2 Bölüm 5)" başlığında). Ayrıntılı
teknik açıklama [README.md](README.md), kullanım [docs/KULLANIM.md](docs/KULLANIM.md).
v2 kuralları kökteki [CLAUDE.md](CLAUDE.md) dosyasında; bu notlarla çeliştiği yerde
CLAUDE.md geçerlidir.

## Değişmeyen kurallar

- Her aşamada yalnızca istenen aşama yapılır; sonraki aşamalara kendiliğinden geçilmez.
- Ölçülmemiş değer gerçek analiz gibi gösterilmez. Örnek veri yalnızca Demo
  modunda ve "Demo" etiketiyle (`data_origin: "demo"`).
- Videolar ve sonuçlar bilgisayardan çıkmaz; analiz sırasında dış bağlantı yok.
- Referans depo (`odhabit-sys/ufc-fight-analyzer`) yalnızca ürün davranışı için
  incelenir; kod kopyalanmaz.
- Hakem kartları ve karar her zaman "AI tahmini, resmi sonuç değildir" olarak
  etiketlenir; momentum hiçbir zaman kazanma olasılığı ya da hakem puanı olarak
  kullanılmaz.

## Önemli kararlar

### Mimari
- Üç süreç: FastAPI (yalnız iş durumu), ayrı analiz işçisi (`python -m
  fight_analyzer.jobs`), Vite/React arayüzü. Hepsi `127.0.0.1`; `start.cmd` tek komut.
- İş kaydı SQLite (WAL); işçi kalp atışı, 30 sn sonra yarım iş yeniden kuyruğa,
  2 denemeden sonra `worker_lost`. Denetim işçinin kalp atışı döngüsünde, 30 sn'de bir; başka bir iş sürerken
  de çalışır (25 Aralık 2026'ya kadar yalnızca açılışta ve kuyruk boşken bakılıyordu: hızlı yeniden açılışta
  yarım iş, kuyruk bitene kadar "çalışıyor" görünüyordu).
- Sürümlü Pydantic sözleşmeleri tek doğruluk kaynağı (şema şu an **2.1.0**);
  JSON Schema ve TS tipleri bundan üretilir, `check.cmd` güncelliğini denetler.
  Üretilen dosyalar (şema, TS tipleri, overlay dosyaları) `.gitattributes` ile her
  checkout'ta LF; denetim bayt bayt karşılaştırır ve gevşetilmedi.
- Önbellekler içerik adresli (anahtar = girdilerin özeti), pickle yok
  (JSON + `allow_pickle=False` .npy). Her önbelleğin kendi sürüm sabiti var
  (`KEY_SCHEMA "1.2.0"`, `IDENTITY_VERSION 7`, `CAMERA_VERSION 2`,
  `EVENTS_VERSION 6`, `MOMENTUM_VERSION 4`, `BROADCAST_VERSION 4`); mantık değişince
  ilgili sürüm artırılır, şema sürümü saatler süren poz çıkarımını yeniden yaptırmaz.
- Dosya ve önbellek klasörleri geçici adla hazırlanıp tek adımda yerine taşınır (`fsutil`). Windows, taşınan ya
  da değiştirilen dosya başka bir süreçte açıkken bunu reddeder (WinError 5 / 32). 25 Aralık 2026'da bir analiz
  bu yüzden poz aşamasında düştü: işçi `preview.json`'ı yenilerken analiz sayfası okuyordu. Taşıma artık tek
  yerde, `fsutil.replace_with_retry`: 5 sn boyunca yeniden dener, sonra hatayı yükseltir; hedefte klasör zaten
  varsa beklemez. Yeni kod `os.replace`'i doğrudan çağırmaz. API'nin olay döngüsünde çağrılmaz (yükleme onu ayrı
  bir iş parçacığında çalıştırır).
- Canlı önizleme yalnızca ekran içindir: yazılamazsa uyarı kaydedilir, analiz sürer ve 60 sn sonra yeniden denenir
  (kalıcı bir kilit her pakette 5 sn bekletmesin). Okunamayan önizleme "henüz yok" sayılır.

### Video ve poz
- Yüklenen video sabit kare hızlı, tarayıcıda oynatılabilir bir analiz kopyasına
  dönüştürülür (en fazla 1080p/30 fps, ses korunur); her şey bu kopyanın kare
  numaralarına bağlıdır.
- Poz: resmi Ultralytics YOLO26 pose (varsayılan `yolo26s`), SHA-256 sabitli,
  `ULTRALYTICS_SAFE_LOAD`, `YOLO_OFFLINE`. Model yalnızca kurulumda / açık komutla
  indirilir, analiz sırasında indirilmez.

### Kimlik takibi
- Çekim içi OC-SORT parçaları + görünüme (şort/gövde) dayalı kalıcı kimlik; kesimden
  sonra yalnızca görünüm. Kullanıcı birden çok karede seçim/düzeltme ve "bu karede
  görünmüyor" işareti ekleyebilir; yeniden seçim pozları yeniden çıkarmaz.
- Emin olunamayan yerde kimlik "belirsiz" kalır (yanlış atamak yerine).
- "Tarafları değiştir" seçim noktalarını ve adları takas eder; kişiye ait kullanıcı
  girdileri (bitişte kazanan, puan kesintileri) kişiyle birlikte taşınır. 8 Kasım
  2026'daki düzeltmeye kadar bu girdiler köşede kalıyor, yani diğer dövüşçüye geçiyordu.

### Hareket, olaylar, momentum
- Kamera hareketi arka plandan (LK + RANSAC, grafik maskesi) çıkarılır; hızlar gövde
  boyu/sn, fps'ten bağımsız. Düşük güvenli eklemler geçersiz.
- Vuruş = "deneme"; 2B örtüşme = "olası temas"; knockdown/takedown "olası".
  Aşama 9'da **olası etki** eklendi: temasın hemen ardından rakibin başının
  omuzlarına göre ≥0,3 gövde boyu savrulması (eşik doğrulanmadı). v2 Bölüm 3a'dan
  beri her vuruş ayrıca hedef bölge, tahmini sonuç (isabet/blok/ıska/belirsiz) ve
  önemli vuruş bilgisi taşır; hasar sinyalleri ayrı bir listedir (aşağıda). v2 Bölüm
  3b'den beri kare bazlı grappling durumu (mesafe, klinç, yerde kırmızı/mavi üstte,
  karmaşa) ve geçişlerinden takedown, deneme, ters çevirme, kalkma, olası submission.
- Momentum: açıklanabilir puan defteri, 20 sn yarı ömür,
  kırmızı % = 100·(m₁+4)/(m₁+m₂+8). Deneysel; "kazanma olasılığı değildir".

### Senkron ve dışa aktarma
- Tarayıcı `requestVideoFrameCallback` ile gösterilen kareye bağlı; istatistikler
  kare zamanının saf fonksiyonu (t = kare·1000/fps), biriktirilmez.
- Dışa aktarma ayrı bir iş (MP4 + CSV + JSON); tarayıcı ile aynı formüller
  (`export/frames.py` ↔ `model/measured.ts`), ortak test dosyası
  `shared/fixtures/frame-metrics.json` iki tarafta da denetlenir. Efekt süreleri ve
  renkler `shared/overlay-style.json` içinde tek kaynak.
- Videodaki ad etiketleri (12 Kasım 2026): tüm iskeletlerden sonra çizilir ve
  hiçbir zaman üst üste binmez, çerçevenin içinde kalır. Önce kafanın üstünde
  ortalanır ve çerçeveye sıkıştırılır; çakışan iki etiket, her biri kendi
  kafasının hizasını örtmeye devam edecek kadar yana itilir; yetmezse üst üste
  dizilir (kafası yüksekte olan üstte; yukarıda yer yoksa diğeri alta). MP4'te
  etiketler üst bandın altında kalır. Aynı kural ve aritmetik
  `frontend/src/player/labelLayout.ts` ↔ `backend/fight_analyzer/export/label_layout.py`;
  ortak test dosyası `shared/fixtures/label-layout.json` iki tarafta da denetlenir.

### Dışlanan bölümler (tekrar / ağır çekim)
- Dışlanan bölüm maç süresi değildir: olaylar sayılmaz/puanlanmaz, süreye bağlı
  puan ve ölçüm birikmez, momentum donar (maç zamanıyla söner). Otomatik ve elle
  dışlanan bölüm için anlam aynıdır.
- v2 Bölüm 2b'den beri otomatik de bulunur (aşağıdaki bölüm); kullanıcı ayrıca
  elle işaretleyebilir.

### Maç ayarları ve raunt tespiti (v2 Bölüm 2a, 13 Kasım 2026)
Bölüm 2 üç aşamada yapılıyor (a: maç ayarları ve raunt tespiti, b: yayın
kesmeleri ve replay ayıklama, c: kimlik takibi); bu kararlar (a) içindir.
- **Raunt kaynağı ve önceliği:** elle > scorebug saati (OCR) > raunt arası
  (pozlar). Elle girilen raunt (`MatchSetup.rounds`) aynı numaralı otomatiği ezer
  ve otomatik tespit onu asla değiştirmez; silinen otomatik raunt
  `cleared_rounds`'ta tutulur; elle rauntla çakışan ya da sırası tutmayan otomatik
  raunt notla dışarıda kalır. Birleştirme tek yerde: `fight_analyzer/rounds.py`;
  sonuç `Job.rounds`, hakem kartları da bunu kullanır. Raunt işaretleri kişiye ait
  değildir; taraf değiştirmede dokunulmaz.
- **Maç ayarları (`BoutConfig`):** raunt sayısı ve süresinin kaynağı artık burası;
  `MatchSetup`'taki aynı alanlar kopyalanır (eski analizlerde varsayılan olarak
  oradan okunur). Adlar tek kaynak olarak `params.names`'te kalır. Raunt
  seçenekleri ve süreler `RulesetSettings`'te (koda gömülü değil).
- **Saat alanı:** model kullanılmadan, ekranda sabit kalan ve videoyla geri sayan
  metin kutusu seçilir (arena ekranlarındaki saat kamerayla kaydığı için elenir).
  Raunt kutusunun okuma alanı saatten uzağa doğru genişletildi: örnek yayında
  R2'de "R2"nin önüne çubuk geliyor ve yazı kayıyordu (dar kutu boş okuyordu).
  Kısa "R1" kutusu düşük güvenle okunduğu için ayrı eşik (0,3) ve raunt başına oy.
- **Saat okuma kuralları:** okuma = (video zamanı, kalan saniye; ekran yukarı
  yuvarlar). Koşu yalnızca saat yukarı sıçrayınca biter (okunan raunt numarası
  tek başına bölmez); üç okumaya kadar tutarsız blok ve koşu kenarındaki tutarsız
  okuma atılır; 20 sn'den kısa koşu raunt değildir. Başlangıç tepeden geriye
  hesaplanır; 0:00'da biten tam, üstünde donan erken biten (`partial`), kaybolan
  son okumada kesilen sayılır.
- **OCR:** PaddleOCR `en_PP-OCRv5_mobile_rec` + `onnxruntime` 1.31.1 (kullanıcı
  onayıyla). OpenCV 4.14 DNN modeli yükleyemedi (dinamik `Reshape`). Model yalnızca
  kurulumda/açık komutla, sabit commit ve SHA-256 ile iner; yoksa saat okunmaz,
  analiz durmaz. Kaynak ve lisans README'de.
- **OCR'sız raunt arası tespiti:** pozlardan, düşük güvenle (≤ 0,5); ara
  bulunamazsa raunt iddia edilmez. Gerçek raunt arası içeren görüntü olmadığı için
  yalnızca kurallar sentetik testlerle denendi.
- **Ad önerisi:** yalnızca öneri; onaysız uygulanmaz ve dolu bir adın üstüne
  yazmaz (scorebug çoğunlukla soyadını gösterir); soldaki ad kırmızıya önerilir;
  büyük harften dönüşüm yerelden bağımsız (`ILIA` → `Ilia`).
- **Eski analizler:** açılır; `Job.outdated` doluysa "Bu analiz eski sürümle
  yapıldı — yeniden işle" bandı. Yeniden işleme kaynak video dosyasını ister
  (`video_prep` onu denetler).
- **Ölçüm (örnek yayın topuria-volkanovski.mp4, 9:00, ayar için kullanıldı;
  doğruluk değildir):** R1 10,5–310,5 sn (tam), R2 317,5–530,5 sn (kısmi, saat
  1:28'de durdu = resmi 3:32 KO); karelerden okunan saatle dört sınır da ±1 sn
  içinde. Yayın aşaması işçide 71,7 sn (tek başına 40–50 sn); poz 3091 sn'ye göre
  ≈ %2 ek süre. OCR'sız elle kurulum ≈ 6–8 etkileşim (bir dakikanın altında).
- **Yerel test malzemesi:** örnek videodan türetilen klip/kare ve karalama veri
  dizinleri yalnızca `local/` altında (`.gitignore`); repodaki testler tamamen
  sentetik (Pillow'un gömülü fontu ve Windows fontları).
- (a) onaylandı (14 Kasım 2026); `v2/bolum-2` dalında, merge/push kullanıcının
  sözüyle.

### Yayın kesmeleri ve tekrar ayıklama (v2 Bölüm 2b, 14 Kasım 2026)
- **Dört sinyal, en az ikisi dövüş dışı:** scorebug'ın kaybolması ya da tekrar yazısı;
  dövüş saatinin durması; logo geçişi; ağır çekim. "Tekrar" etiketi için tekrar
  yazısı, logo geçişi ya da ağır çekimden en az biri gerekir; yalnızca "scorebug
  yok + saat durdu" varsa bölüm tekrar değildir (kullanıcı kararı, 14 Kasım 2026):
  tek bir etkin rauntun tamamen içindeyse yerinde kalır ve **"mola"** (`timeout`)
  adını alır; **"ara" (`break`) yalnızca raunt dışındaki bölümdür** (kullanıcı
  kararı, 14 Kasım 2026; şema 1.9.0). Ad `nonfight.combine` içinde, istek anında
  verilir (etkin rauntları bilen tek yer); tespit önbelleği ve `BROADCAST_VERSION`
  (3) değişmedi, yeniden işleme gerekmez. Sinyaller yayın aşamasının
  aynı geçişinde (2 Hz) toplanır; logo geçişi takip hazırlığının kare değişim
  dizisinden, ağır çekim pozlardan gelir (yeni video okuması, yeni bağımlılık yok;
  hazırlık anahtarı değişmedi).
- **Saat çalışıyorsa görüntü canlıdır:** dövüş saatinin işlediği bilinen süre her
  adaydan çıkarılır. Raunt başında scorebug birkaç saniye geç geldiği (örnek
  yayında 3 sn) ve sponsor grafiği saati kapatabildiği için bu kural olmadan
  raundun ilk saniyeleri dışlanıyordu. Bilinmeyen sinyal kanıt sayılmaz.
- **Scorebug görünürlüğü OCR'sız ölçülür:** saatin çevresindeki şeridin, saatin
  okunduğu arama karelerinden öğrenilen medyan görünümüyle korelasyonu. Saat
  okuması tek başına yetmezdi (saniyede bir, OCR hatasına açık).
- **Ağır çekim yalnızca destekleyici:** eklem hızının canlı medyana oranı sakin
  dövüş anında da düşer; bu yüzden aday üretmez. Hız 0,1 sn'lik tabanla
  ölçülür (kare tekrarıyla yapılan ağır çekim tek kare farkında tam hızlı
  görünüyordu). Eşik 0,65: yarı hızdaki sentetik kopya 0,60 verdi, aynı görüntü
  canlıyken 0,99; canlı 6 sn'lik pencerelerin ≈ %1–3'ü bu eşiğin altında.
  **Sentetik veriyle ayarlandı, geçici:** bu eşik ve diğer tekrar eşikleri
  (`BroadcastSettings`) gerçek tekrar içeren bir kayıt gelene kadar geçicidir
  (kullanıcı kararı; kayıt bulursa verecek).
- **Dövüş dışı bölümler rauntlardan, yalnızca kesin olduğunda:** R1'den önce
  giriş, art arda numaralı rauntlar arası ara. Son raunttan sonrası yalnızca
  planlanan son rauntsa ya da kullanıcı o raunt için erken bitiş girdiyse "maç
  sonrası" sayılır; aksi halde orada bulunamamış bir raunt olabilir. Örnek yayın
  tam bu durumda (R2'de nakavt, 5 raunt planlı, saat durmadan kayboluyor):
  burada yayın sinyali devreye girer (son rauntten sonra scorebug hiç dönmüyorsa
  "maç sonrası", güven 0,6). Bu, plandaki "raunt içinde saat durursa stoppage"
  kuralına ek bir karardır.
- **Geri alınanlar aralık olarak saklanır** (`params.dismissed_auto`), kimlikle
  değil: otomatik bölüm, saklı aralıkla IoU ≥ 0,5 olduğu sürece kapalıdır. Raunt
  kenarı oynayınca kimlik değişir ama geri alma korunur; bölüm gerçekten
  değişince yeniden dışlanır. O an karşılığı olmayan aralıklar da saklanır
  (raunt geçici silinmişse geri gelince kapalı kalsın).
- **Tek etkin liste:** kullanıcının bölümleri + geri alınmamış otomatikler
  (`nonfight.effective`), her yerde `ScoringSummary.exclusions`.
- **Momentum API'de yenilenir:** raunt, maç ayarı, bitiş ve geri alma listeyi
  değiştirince momentum istek içinde yeniden hesaplanır (kullanıcının 9 dk'lık
  analizinde olayları okuma 0,06 sn + hesap 0,04 sn). İşçi üzerinden gitmek
  sonuç ekranını her raunt kenarı sürüklemesinde kapatıp açıyordu. İşçide olan
  ağır işler değişmedi; iş "tamamlandı" değilse liste işçinin momentum aşamasında
  uygulanır. Kullanıcının kendi bölümleri (`PUT /exclusions`) de aynı yoldan
  anında uygulanır (kullanıcı kararı): uç artık 202 yerine 200 döner, iş kuyruğa
  girmez; analiz işlenirken 409 `job_busy` verir.
- **Eski analizler:** yayın sürümü 2'den küçükse otomatik bölüm üretilmez (sonuç
  arkadan değişmesin) ve yeniden işleme bandı çıkar.
- **Saat alanı çizimi:** "Saat alanını düzelt" scorebug'ın göründüğü kareye geçer
  (`scorebug_frame`), bitince seçim karesi ve seçimler geri gelir.
- **Ölçüm (ayar seti; doğruluk değildir):** örnek yayın
  (topuria-volkanovski.mp4, 9:00): giriş 0–10,5 sn, raunt arası 310,5–317,5 sn,
  maç sonrası 530,5–540,5 sn (scorebug nakavttan hemen sonra kayboluyor; güven
  0,6); rauntlar değişmedi. Bu videoda tekrar yok. Kullanıcı kararıyla örnek
  videodan üretilen sentetik klip (83 sn; canlı bölümün ortasına logo geçişli,
  scorebug'sız, yarı hızda 16 sn'lik kopya; yalnızca `local/` altında): tekrar
  36,0–53,5 sn bulundu (eklenen 36,0–53,4 sn), dört sinyal birden, güven 0,9.
  Dışlanan olay: örnek yayında 113 olaydan 1'i (maç sonrası); klipte
  tespit edilen 2 olayın hiçbiri tekrarın içinde değil (tek seçim noktasıyla
  kırmızı köşenin kimliği klibin çoğunda belirsiz kaldı; kimlik (c)'nin konusu).
  Yayın aşaması örnek yayında 60,8–70,4 sn (üç koşu; 2a'da 61,1–71,7 sn),
  klipte 16,9 sn (poz 443,9 sn); analiz süresindeki artış ölçüm gürültüsünün
  içinde, ≈ %0 (örnek yayında poz 3091 sn).
- **Yerel malzeme:** sentetik klip `local/replay-clip/replay-synthetic.mp4`
  (git'e girmez; 4 Aralık 2026'da kullanıcının sözüyle silindi, karalama işi 45531e64 yüklemesiyle
  `local/fa-data`'da duruyor); repodaki testler Pillow ile çizilen sentetik yayını kullanır
  (`tests/support/scorebug.py`, etiketli tekrar dahil).
- **Bilinen sınırlar:** gerçek tekrar içeren bağımsız kayıtla doğrulanmadı
  (kullanıcı bulursa verecek). Scorebug'sız ve saatsiz yayında yalnızca logo
  geçişi + ağır çekim birlikte tekrar sayılır. Raunt içinde scorebug kaybolur ve
  saat sonradan da okunamazsa tek sinyal kalır, bölüm dışlanmaz. Rauntlar yoksa
  köşe görüntüsü "ara" olarak dışlanır (scorebug yok + saat durdu).
- (b) onaylandı (14 Kasım 2026); `v2/bolum-2` dalında, merge/push kullanıcının
  sözüyle.

### Bölüm 2c için devam notları (14 Kasım 2026)
(c) 15 Kasım 2026'da yapıldı; kararlar bir sonraki başlıkta. Bu notlar o oturumun
girdisiydi. Sonraki oturum buradan başlar. Kurallar CLAUDE.md'de, plan docs/v2-plan.md
Bölüm 2.4–2.5'te; aşamadan sonra commit, notlar, kısa rapor, onay beklenir.

**(c) Kimlik takibi: kullanıcı kararları**
- "Kime ait belirsiz" olaylar momentuma girmez; formül ve ağırlıklar aynı kalır;
  momentum kartında bu yüzden dışarıda kalan olay sayısı gösterilir
  (`MOMENTUM_VERSION` 3).
- 2.5 kapsam seçicisi sade olur (yan paneller Bölüm 5'te kalkacak); kapsam hesabı
  Bölüm 5'in de kullanacağı yeniden kullanılabilir bir fonksiyon olarak yazılır.
- Önce/sonra tablosu: aynı video, aynı seçim (kare 3142, kırmızı det 0 / mavi
  det 1) karalama kopyasında; başlangıç değerleri: Volkanovski 124 numara
  değişimi / %23,4 örtüşme / 59,1 sn belirsiz / en uzun 22,1 sn; Topuria 87 /
  %24,9 / 21,3 sn / 4,3 sn. ~108 kare etiketleme tek tek değil, birkaç ızgara
  görselle yapılır. Sonuçlar "ayar seti" olarak etiketlenir.
- (b)'den kalan gözlem: sentetik tekrar klibinde (tek seçim noktası, kare 57)
  kırmızı köşe 83 saniyenin yalnızca 9,2'sinde ölçülebildi, mavi 79,5'inde; klipte
  2 olay çıktı. Kimlik iyileşmesini denemek için ikinci bir malzeme olarak
  kullanılabilir (karalama işi 45531e64).
- (b)'den kalan teknik not: dışlanan bölüm listesini değiştiren her uç
  `_refresh_momentum` çağırır; (c)'de "Kime ait belirsiz" olaylar momentumdan
  çıkınca `MOMENTUM_VERSION` 3 olur ve bu yol aynı kalır. Karalama kopyasındaki
  yayın önbelleği sürüm 3 anahtarıyla yeniden hesaplanır (≈ 60–70 sn).
- (c) sonunda yalnızca o aşamanın diff'ine tek, küçük bir inceleme ajanı açılabilir;
  kod okumak için ajan açılmaz (kullanım limiti dar).

**Çalışma ortamı**
- Karalama kopyası: `local/fa-data` (kullanıcının 80b67cce işi, önbellekler ve
  1,3 GB yükleme dosyası; yeniden işleme kaynak dosyayı ister; (b)'de eklenen
  sentetik tekrar klibinin işi 45531e64 de burada). `.claude/launch.json`
  "fa-scratch" yapılandırması buraya bakar (8010/5183). Kullanıcının gerçek işine
  dokunulmaz. `local/fa-data` ve `local/replay-clip` **Bölüm 3 bitene kadar
  kalır** (kullanıcı kararı, 16 Kasım 2026; önceki "Bölüm 2 bitince silinir"
  kararının yerine).

### Kimlik takibi ve veri kalitesi (v2 Bölüm 2c, 15 Kasım 2026)
Kod: `tracking/identity.py` (sürüm 7), `tracking/quality.py`, ayarlar
`IdentitySettings` (kimlik önbellek anahtarına girer; hazırlık anahtarına girmez).
- **Asıl kök neden kaçan kamera kesimleriydi.** Örnek yayında hazırlık 36 kesim
  bulmuş, 34'ünü kaçırmıştı (aynı kafes zeminine bakan iki kamera arasında renk
  histogramı 0,05–0,12 oynuyor, eşik 0,12; olağan değişim ≈ 0,004). İzleyici
  kaçan kesimden geçip dövüşçünün geçici numarasını yeni çekimde aynı yerde duran
  kişiye (ör. hakeme) veriyordu; karışık parça "üçüncü kişi" referansı oluyor ve
  dövüşçü bir daha bulunamıyordu (Volkanovski raundun ilk 12 saniyesinde açıkça
  görünürken belirsizdi). Hazırlık anahtarı ve önbelleği değiştirilmedi: kimlik
  katmanı saklı `cut_step` dizisinden tek başına duran tepeleri ek kesim sayar
  (`refine_cuts`: ≥ 0,03 ve çevre medyanının ≥ 6 katı; komşu karede yarısı kadar
  değişim varsa flaş/logo geçişidir) ve parça ile numaraları orada böler. Yeni
  video okuması yok.
- **Görünüm modeli iki geçişle kurulur** (plandaki "en az 20 kesit"): ilk geçiş
  yalnızca seçim karelerini kullanır; güvenli (≥ 0,75), temiz (örtüşmesiz)
  parçalardan dövüşçü başına videoya yayılmış en çok 40 örnek (kısa videoda daha
  azı çıkar, model olanla kullanılır; sentetik klipte 17 / 32) ve iki dövüşçünün
  yanında ≥ 5 kare görülen dövüşçü boyundaki kişilerden (hakem, köşe ekibi) en
  çok 60 "üçüncü kişi" örneği alınır; ikinci geçiş aynı kuralları bu modelle
  çalıştırır. Örnek yayında 38 / 40 örnek (34 / 36 çekimden) ve 52 üçüncü kişi.
- **Üçüncü kişi yalnızca dövüşçü boyundaysa referanstır.** Kafes arkasındaki
  küçük seyirciler kaba görünümleriyle kırmızı köşeye %92–94 benziyor ve onu
  eliyordu; zaten kimlik alamadıkları için (kutu < en büyüğün %35'i) referans da
  olmazlar.
- **Konumsuz yerleştirmede model tabanı:** kesimden ya da uzun kayıptan sonra
  aday, dövüşçünün en az tipik örneğinin diğer örneklerine benzerliği − 0,08
  kadar modele benzemelidir (örnek yayında ≈ 0,88). Bu eşik, maç sonrası seyirci
  çekiminde kırmızı-beyaz bayraklı bir seyircinin mavi köşe sanılmasını kapattı
  (yalnızca "diğer dövüşçüden daha çok benziyor" yetmez).
- **Örtüşmede kare bazında doğrulama:** karenin kendi görünümü dövüşçüye, diğer
  dövüşçü ve üçüncü kişilerden 0,08 daha çok benziyorsa kare "takipte" sayılır
  (vuruş mesafesinde kutular sürekli örtüşür; eskiden karelerin %23–25'i
  "örtüşme"ydi). Doğrulanamayan kare izleyici sürekliliğiyle taşınır ve güveni
  düşer (yakınında doğrulanmış kare varsa × 0,75, yoksa × 0,45). Kesimden sonra
  örtüşen kutudan da kimlik kurulabilir, ama iki kat farkla (0,16).
- **Örtüşen kutudan kurulan kimlik onaylanana kadar düşük güvenlidir** (sürüm 7,
  kullanıcı kararı 16 Kasım 2026: "tamamen kapatma"). Konum bilgisi yokken
  (kesim ya da uzun kayıp sonrası) kimlik örtüşen bir kutudan, yani tek karenin
  görünümüyle kurulduysa, dövüşçünün kareleri "örtüşme" durumunda ve × 0,45
  güvenle tutulur (`IdentityResult.held`); kareler ölçülebilir kalır. Dövüşçü
  **örtüşmesiz 5 karede** kendi görünümüyle doğrulanınca
  (`acquire_confirm_frames`; izleyici sürekliliği kopmadan) kimlik onaylanır:
  o ana kadar tutulan kareler ve sonrası olağan kurallara döner. Kamera kesimi
  ya da görünümle yeniden yerleştirme beklemeyi bitirir; tutulan kareler düşük
  güvenli kalır. İki seçim arasındaki bölgede diğer geçiş aynı kutuyu onaylı
  taşıdıysa onun sonucu geçerlidir. × 0,45 güven `attribution_min` (0,5)
  altındadır: bu karelerdeki olay "Kime ait belirsiz" olur. Örnek yayında
  örtüşen kutudan 44 kimlik kuruldu; 40'ı onaylandı (ortanca 10–13 kare
  sonra), 4'ü onaylanmadan kesime ya da kayba vardı: Volkanovski 49 kare
  (1,6 sn; 38'i nakavt anından hemen önce, 08:47,5–08:48,8), Topuria 5 kare.
  Belirsiz ve ölçülebilir süreler değişmedi; yalnızca "örtüşme" payı arttı
  (aşağıdaki tablo). Bu karelerde sahipliği eşiğin altına inen olay yok:
  "Kime ait belirsiz" olay yine çıkmadı (olay sayıları aynı: 131 ve 15). `IDENTITY_SINCE` 6'da kaldı: sürüm 6 sonuçları bantsız açılır
  (fark yalnızca bu karelerin güveni).
- **Bir dövüşçü diğerinin tam önündeyken iki kutu da öndekine benzer:** örtüşen
  başka bir kutu da aynı dövüşçüye benziyorsa kare doğrulanmış sayılmaz
  (sentetik testin yakaladığı açık: kimlik arkadaki iskelete geçiyordu). Görünümü
  ölçülemeyen, neredeyse aynı kutu (IoU ≥ 0,5) da aynı sonucu verir.
- **Kesimden önce taşınan kareler kesimde düşer:** kesimden sonraki eşleşme,
  kesimden önce izleyici sürekliliğiyle taşınan örtüşme karelerini doğrulayamaz;
  bu kareler "belirsiz" olur (eskiden kesim karesinde hemen eşleşme olursa
  kalıyordu).
- **Geriye dönük sahip düzeltmesi yapılmaz** (plandaki "örtüşme boyunca atanan
  olayların sahibini düzelt" yerine; kullanıcı 16 Kasım 2026'da onayladı):
  takasın hangi karede olduğu bilinemez;
  doğrulanamayan örtüşme kareleri "belirsiz" olur ve orada olay üretilmez,
  taşınan karelerdeki olayların `attribution_confidence` değeri düşer. Kesin
  olmayan olayı gerçekmiş gibi kaydetmeme kuralının gereği.
- **Boy oranı ölçülür, karar için kullanılmaz** (plandaki "boy oranı";
  kullanıcı 16 Kasım 2026'da onayladı). Neden: ölçülen şey boy değil, kutu
  yüksekliğidir ve duruşa (eğilme, çömelme, tekme) ve kameraya uzaklığa göre
  kareden kareye oynar. Örnek yayında iki dövüşçü ayrı dururken (9572 kare)
  kırmızı / mavi kutu yüksekliği oranının ortancası 0,985, ama karelerin %10'unda
  0,81'in altında, %10'unda 1,20'nin üstünde; kırmızı kutu karelerin %46'sında
  daha yüksek. Aynı sıklette gerçek boy farkı %1–3'tür: bu gürültünün çok
  altında kalır ve bir karede kimin kim olduğunu söyleyemez; karara girerse
  öne eğilen ya da uzakta duran dövüşçüyü yanlış kişiye iter. Bu yüzden yalnızca
  `AppearanceSummary.height_ratio` olarak raporlanır.
- **Geçici numara değişimi son sonuç üzerinden sayılır** (kesimlerde ve iz
  koptuğunda bir kez). Eski sayım ileri ve geri geçişleri topluyordu; tek
  seçimle 124 gösteriyordu, aynı sonuçta yeni tanımla 90'dır. Kesim sayısı
  arttığı (36 → 70) ve daha çok kare izlendiği için sayı düşmedi (90 → 102):
  bu bir izleyici ölçüsüdür, kimlik hatası değildir.
- **`attribution_confidence`:** olayın aktörünün (aktörsüz olayda iki dövüşçünün
  küçüğü) olay karelerindeki ortalama kimlik güveni; `attribution_min` (0,5,
  `MotionSettings`) altı "Kime ait belirsiz" (`attribution_uncertain`). Bu
  olaylar listede ve şimdilik sayımlarda kalır, momentuma girmez (kullanıcı
  kararı; `MOMENTUM_VERSION` 3, formül ve ağırlıklar aynı); momentum kartı kaç
  olayın dışarıda kaldığını yazar. Sayımlardan çıkmaları Bölüm 3'ün işidir
  (aşağıda "Bölüm 3 ve 4 için notlar"). Örnek yayında ve sentetik klipte böyle
  olay çıkmadı (en düşük 0,70 ve 0,75); davranış sentetik testlerle denendi.
- **Veri kalitesi kare başına bit maskesidir** (`quality.npy`): ölçülemez +
  dört neden (eksik görüntü, uzak/kötü kamera açısı, örtüşen dövüşçüler, düşük
  görüntü kalitesi). Özet tek fonksiyondur (`quality.summarize`: herhangi bir
  kare aralığı, dışlanan bölümler dövüş süresi değildir); API tüm maç ve etkin
  rauntlar için döner (`GET /jobs/{id}/tracking/quality`), tarayıcı aynı hesabı
  oynatma anına kadar olan kapsam için zaman çizelgesinden yapar
  (`model/quality.ts`); ikisi `shared/fixtures/track-quality.json` ile denetlenir
  (`python -m tests.support.quality_fixture`). Paylar iki tarafta da dört
  ondalığa, yarımlar yukarı yuvarlanır (Python'ın çifte yuvarlaması değil) ve
  nedenler yuvarlanmış paya göre sıralanır; dosyada tam yarım düşen değerler var.
  Bulanıklık ve çözünürlük eşikleri
  örnek yayında hiç tetiklenmedi (yayın net ve yakın): geçici değerlerdir.
- **Kapsam (2.5):** tutarsızlığın nedeni "ölçülebilen süre"nin oynatma anını,
  diğer kimlik satırlarının tüm videoyu izlemesiydi. Artık yan panellerin tümü
  tek kapsamı kullanır: Şu ana kadar · Raunt · Tüm maç (`model/scope.ts` →
  `scopeRange`, Bölüm 5 de bunu kullanacak). Momentum kapsamsızdır (oynatma
  anındaki değer). MP4/CSV dışa aktarma "şu ana kadar"ı yansıtmaya devam eder.
- **Eski analizler:** açılır; `TrackingSummary.version < 6` ise
  `identity_outdated` bandı çıkar, veri kalitesi satırları "tüm video" etiketiyle
  eski toplamları gösterir, kapsam yalnızca istatistiklere uygulanır.
- **Ölçüm (ayar seti; doğruluk değildir).** Aynı video, aynı seçim (kare 3142),
  karalama kopyası; "önce" = kimlik sürüm 5 sonucu, iki sütun da yeni tanımlarla
  hesaplandı:

| Kapsam | Dövüşçü | | Geçici numara değişimi | Örtüşme | Belirsiz | En uzun belirsiz | Ölçülebilir |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Tüm video | Volkanovski (kırmızı) | önce | 90 (eski sayım: 124) | %23,4 | 59,1 sn | 22,1 sn | %82,9 |
| | | sonra | 102 | %6,5 | 31,0 sn | 8,2 sn | %89,3 |
| | Topuria (mavi) | önce | 87 | %24,9 | 21,3 sn | 4,3 sn | %90,8 |
| | | sonra | 89 | %4,5 | 19,8 sn | 4,3 sn | %92,4 |
| Dövüş süresi (R1+R2) | Volkanovski | önce | 89 | %24,5 | 35,5 sn | 11,6 sn | %86,7 |
| | | sonra | 99 | %6,4 | 12,2 sn | 1,6 sn | %92,7 |
| | Topuria | önce | 82 | %24,6 | 14,7 sn | 3,2 sn | %93,2 |
| | | sonra | 86 | %3,9 | 8,5 sn | 2,1 sn | %95,1 |
| R1 | Volkanovski | önce → sonra | 51 → 59 | %24,8 → %4,6 | 17,8 → 3,7 sn | 11,6 → 1,3 sn | %88,8 → %94,6 |
| | Topuria | önce → sonra | 51 → 54 | %23,8 → %4,2 | 11,0 → 8,1 sn | 3,2 → 2,1 sn | %91,8 → %93,6 |
| R2 | Volkanovski | önce → sonra | 38 → 40 | %24,2 → %9,0 | 17,7 → 8,5 sn | 4,4 → 1,6 sn | %83,7 → %90,0 |
| | Topuria | önce → sonra | 31 → 32 | %25,9 → %3,5 | 3,7 → 0,4 sn | 1,2 → 0,1 sn | %95,3 → %97,1 |

  Sentetik tekrar klibi (83 sn, tek seçim): kırmızı köşe belirsiz 73,0 → 1,7 sn,
  ölçülebilir %11 → %97; olay 2 → 15; tekrarın içindeki 2 tekme dışlandı (aynı
  tekmeler canlı bölümde de sayılıyor). Örnek yayında olay 113 → 131, dışlanan 1.
  **Gözle denetim:** 108 kare (70 kesimin her birinden 20 kare sonrası + yeni
  kazanılan aralıklardan 38 kare, ızgara görsellerle): 107 doğru, 1 yanlış (maç
  sonrası seyirci çekimi; model tabanıyla kapatıldı, o kare artık belirsiz). Son
  sonuçta 26 kare yeniden bakıldı: hata yok. İnceleme düzeltmelerinden sonra
  denetlenen sonuca göre yeni ya da farklı atama yok (yalnızca 15 kare daha
  belirsiz oldu). Kalan belirsiz süre çoğunlukla bir
  dövüşçünün diğerinin arkasında kaldığı ya da sırtı dönük, şortu kadraj dışı
  yakın planlardır.
- **Süre:** kimlik adımı 2,7 → 6,4 sn (iki geçiş + doğrulama), kalite maskesi
  0,01 sn; 9 dakikalık videoda toplam analiz süresine etkisi ≈ %0,1 (poz 3091 sn).
- **Bilinen sınırlar:** tek yayın ve ondan türetilen kliple ayarlandı; şort
  renkleri çok farklı (siyah / kırmızı). Benzer şortlu dövüşçülerde model tabanı
  ve doğrulama payları yetmeyebilir; sistem o durumda belirsiz bırakır. Ek kesim
  kuralı yalnızca ani kesimi bulur (yumuşak geçişleri değil). Dışa aktarılan
  JSON'da raunt bazlı kalite özeti yok; Bölüm 4'te gelecek (aşağıdaki notlar).
- **İnceleme (tek küçük ajan, yalnızca kimlik/kalite diff'i):** yuvarlama ve
  neden sırası eşitliği, boş aralık, kullanılmayan `model_min_samples` ayarı
  (kaldırıldı), yukarıdaki iki uç durum düzeltildi. İncelemenin bilerek
  bıraktığı konu (kesimden sonra örtüşen kutudan tek karenin görünümüyle kimlik
  kurulması) kullanıcı kararıyla sürüm 7'de "onaylanana kadar düşük güvenli"
  oldu (yukarıda); benzer şortlu dövüşçülerde yeniden bakılmalı.
- **Sürüm 7 sonrası ekran denetimi (16 Kasım 2026):** karalama kopyasındaki iki
  iş yeniden işlendi (kimlik sürüm 7; inceleme düzeltmeleri de bu sonuçta).
  Kapsam (Şu ana kadar · Raunt · Tüm maç) ve veri kalitesi satırları API
  değerleriyle aynı, iki temada; tutulan karede (08:48) kırmızı köşe "Örtüşme"
  görünüyor ve iskelet doğru kişide. Takip kaydında aynı karede aynı dövüşçüye
  iki kontrol kaydı düşünce çıkan React anahtar uyarısı düzeltildi
  (`TrackingLog`: anahtara kayıt türü eklendi).
- (c) `v2/bolum-2` dalında; merge/push kullanıcının sözüyle.

### Bölüm 3 ve 4 için notlar (kullanıcı kararları, 16 Kasım 2026)
- **Bölüm 3, `RoundFeatures`:** "Kime ait belirsiz" olaylar
  (`FightEvent.attribution_uncertain`) dövüşçü sayımlarına girmez; raunt
  özelliklerinde ayrı bir "belirsiz" sayısı olarak tutulur ve arayüzde öyle
  gösterilir. Bugün yan paneldeki sayımlarda duruyorlar (yalnızca momentum
  dışında); `RoundFeatures` yazılırken yan panel sayımları da aynı ayrımı
  kullanır. Olay sahipliği düzeltmeleri (3.6) bu olayları bir dövüşçüye
  bağlayabilmelidir.
- **Bölüm 4, `JudgingResult.data_quality`:** raunt bazlı veri kalitesi özeti
  dışa aktarılan JSON'a bu alanla gelir; şimdi eklenmedi. Kaynak hazır:
  `tracking/quality.py` → `summarize` (herhangi bir kare aralığı) ve
  `GET /jobs/{id}/tracking/quality` (tüm maç + etkin rauntlar).
- **Karalama verisi:** `local/fa-data` ve `local/replay-clip` Bölüm 3 bitene
  kadar kalır. **Güncel (4 Aralık 2026):** `local/replay-clip` silindi; `local/fa-data` Bölüm 4 ve 6 için kalır
  (Khabib–Poirier'in ≈ 90 dk'lık poz çıkarımı içinde).
- **Bölüm 3 planına kullanıcı yanıtları (17 Kasım 2026):** (1) dirsek ve yerde vuruş
  momentumda "vuruş denemesi" ağırlığıyla, formül aynı (3a'da yapıldı); (2) (c)'deki
  düzeltmeler momentumu da etkiler: sayımlar, kartlar ve momentum tek etkin olay
  listesini kullanır; (3) (b)'de klinç kontrolü ayrı bir alanda, düşük güvenli
  tahmin; merkez tutma "ölçülmedi" diye işaretlenir; (4) (c)'de oynatma anı kapsamı
  API'den gelir, hızlı sarmada eski istekler iptal edilir ve yalnızca son isteğin
  sonucu gösterilir; (5) grappling için kullanıcının Masaüstündeki
  `full-fights/khabib_vs_dustin` kaydı yalnızca yerelde kullanılır (repoya ve
  testlere girmez); (6) git akışı Bölüm 2'deki gibi (dal `v2/bolum-3`, aşama başına
  commit, merge/push kullanıcının sözüyle); (7) nakavt için kimlik çıkarımı (3a'da).

### Vuruş olayları ve hasar sinyalleri (v2 Bölüm 3a, 17 Kasım 2026)
Bölüm 3 üç aşamada yapılıyor (a: vuruş olayları ve hasar sinyalleri, b: grappling
durumları, kontrol ve baskınlık, c: `RoundFeatures` ve düzeltme katmanı); bu kararlar
(a) içindir. Kod: `motion/strikes.py` (hedef bölge, sonuç), `motion/damage.py`
(hasar sinyalleri, çıktı düşüşü), `motion/events.py`. Ayarlar `MotionSettings`'te
(olay önbellek anahtarına girer) ve `FeatureSettings`'te (istek anında; hiçbir
anahtara girmez). Şema 1.11.0, `EVENTS_VERSION` 4, `MOMENTUM_VERSION` 4. Poz,
takip hazırlığı, kimlik (7), kamera ve yayın önbellekleri değişmedi: mevcut
analizler `events_outdated` bandıyla açılır, "Yeniden işle" yalnızca olayları ve
momentumu hesaplar (örnek yayında 18 sn).
- **Sözleşme:** `FightEvent` + `target_zone`, `outcome`, `outcome_confidence`,
  `significant`, `phase`, `evidence`; yeni türler `elbow`, `ground_strike`;
  `DamageSignal` ve `EventTimeline.damage`; `EventsSummary.version` ve
  `damage_signals`; `FighterEventCounts` + `landed_strikes`, `significant_attempts`,
  `significant_landed`; `AnalysisExport.damage`. Eski olaylarda yeni alanlar boştur
  ve arayüzde görünmez (uydurulmaz).
- **Hedef bölge:** vuran yüzey (yumrukta bileğin 0,18 gövde boyu ötesi, tekmede ayak,
  bilek ve kaval ortası, diz ve dirsekte eklemin kendisi) tepe anından 0,05 sn önce
  ile 0,2 sn sonra arasında izlenir. Bölgeler: kafa çemberi, omuz ortası–kalça ortası
  çizgisinin çevresi, uyluk ve kaval. Yumruk ve dirsek yalnızca kafa ve gövdeye
  gider. Uzvun en çok yaklaştığı bölge hedeftir; temas anı uzvun bölgeye **ilk
  ulaştığı** karedir (en derin örtüşme değil: tekme geri dönerken en derindir).
- **Sonuç:** isabet = bölgeye ulaşma + hemen ardından net tepki (vuruş doğrultusunda
  baş savrulması ≥ 0,15, gövdenin vuruş yönünde itilmesi ≥ 3,0 gövde boyu/sn, vurulan
  bacağın diz ya da bileğinin oynaması ≥ 0,5); blok = korumaya (ön kol + eldiven,
  yarıçap 0,22) değdi, tepki yok; ıska = hiçbir bölgeye ve korumaya 0,3'ten yakın
  değil; gerisi "sonuç belirsiz". Belirsiz ıska değildir.
- **Neden bu eşikler (ayar seti; doğruluk değildir):** ilk eşiklerle (doğrultusuz baş
  hareketi 0,12, itilme 1,2, bacak 0,25) örnek yayında 26 isabet çıktı. Sistemin
  sonucunu görmeden yapılan 72 vuruşluk ızgara denetiminde (her sonuç sınıfından
  sabit seed'le; ≈ 34'ünde ben de karar veremedim, 8'i hiç vuruş değildi) isabet
  dediklerinin yalnızca yarısında isabet gördüm. Dövüşçüler sürekli hareket ediyor
  (gövde itilmesi ölçüsünün ortancası 0,84), kaçınan baş da oynuyor. Ayardan sonra
  örnek yayında 5 isabet: işaretledikleri gördüklerimle uyumlu (3/3), ama gördüğüm
  isabetlerin yalnızca 3/7'sini yakalıyor. **Temkinli tarafta bırakıldı.** Blok
  denetimde iyi tuttu (eğilim verebildiğim 15'in 12'si).
- **Önemli vuruş:** mesafede her vuruş; klinçte ve yerde yalnızca tepe hızı eşiğin
  1,4 katını geçenler. Faz şimdilik mevcut klinç ve "yerde" kurallarından gelir;
  (b)'de durum makinesine bağlanacak. Örnek yayında klinç yok: tüm vuruşlar mesafede.
- **Dirsek:** dirsek önde (bileğin hızının en az 0,8'i), kol katlı (≤ 0,55 kol boyu),
  omuz hizasına kalkar, rakibin üst gövdesine doğru 0,6 üst kol boyu uzanır ve kafa ya
  da gövde bölgesine 0,35 içinde yaklaşır; dövüşçüler arası ≤ 1,2. Sentetik "koruma
  kaldırma" klinç mesafesinde hâlâ dirsek görünebiliyor (bilinen sınır). Örnek yayında
  3 dirsek; gerçek görüntüyle doğrulanmadı.
- **Yerde vuruş:** rakip yerdeyken kol vuruşu; uzanma şartı yok, hız ≥ 4,0.
  "Vuruş denemeleri" sayısına ve momentumda "vuruş denemesi" ağırlığına girer
  (dirsek de; kullanıcı kararı). Momentum formülü aynı.
- **Deneme tespitinde doğrulamada bulunan iki düzeltme** (planda "eşikler aynı
  kalır" denmişti; bu ikisi eşik değil, hata): (1) tepe anı, uzvun rakibe doğru
  hareket ettiği karelerin en hızlısıdır. Vuruş ve geri dönüşü tek hız bölümü
  oluşturup geri dönüş daha hızlıysa deneme eleniyordu (nakavt kroşesi böyle
  kaçıyordu). (2) Kendi tekmesi sırasındaki kol savruluşu (tekme bulunamasa bile:
  hızlı ve yükselen bacak) ve ayaktaki rakibin kalça hizasının altına inen el
  (tekmeyi tutma ya da bloklama) deneme sayılmaz. Örnek yayında vuruş denemeleri
  129 → 126 (yumruk 107 → 99, tekme 19 → 20, diz 3 → 4, dirsek 0 → 3).
- **"Yerde":** duruş "yerde", ya da kalça ayaktayken ölçülen yüksekliğinin %65'ine
  indi (duvara yaslanıp oturan dövüşçü 2B'de dik görünür ve eski kural onu "geçiş"
  sayıyordu). Belden eğilip vuran (bacaklar düz) artık "yerde" sayılmaz (kinematikte
  düzeltme). Düşme = kararlı ayakta → kararlı yerde. Yere iniş, kontrol, "altında
  kalanın kolları sayılmaz" ve sinyallerdeki duruş aynı tanımı kullanır.
- **Knockdown / kayma / takedown:** öncesinde rakibin vuruşu varsa ve klinç yoksa
  knockdown, ama vuruşların hepsi net ıskaysa kayma ("Yere indi; öncesindeki vuruş
  isabet etmedi"); yakın temas varsa takedown; yoksa kayma.
- **Nakavt (kullanıcı önerisi):** bir dövüşçü yüksek güvenle (≥ 0,75) izlenip
  ayaktayken, diğerinin kimlikli bölümüne bitişik, aynı iz numarasındaki kişi 1,5 sn'ye
  kadar o dövüşçü sayılır (`infer_presence`; yalnızca düşmeler için, kinematik yalnızca
  çıkarım karelerinin ±4 sn çevresinde). Böyle bulunan knockdown "olası", güveni
  ≤ 0,40, kanıtında `identity_inferred`; momentum puanı almaz (eşik 0,5). Öncesindeki
  vuruş olay listesine eklenmez (kimlik o anda doğrulanmamıştı). **Örnek yayında:**
  527,9 sn'de Volkanovski için olası knockdown; öncesindeki vuruş 0,43 sn önceki sol
  kroşe (görüntüde yüze geliyor, sistem "olası temas" dedi). Görsel:
  `local/bolum3a/nakavt-knockdown.jpg` (git'e girmez).
- **Hasar sinyalleri:** knockdown, ağır kafa vuruşu (isabet + doğrultulu baş savrulması
  ≥ 0,3), sarsılma, zorunlu geri çekilme. Çıktı düşüşü (kümülatif) raunda ve dışlanan
  bölümlere bağlı olduğu için önbellekte değil, istek anında hesaplanır
  (`GET /events` ≈ 20 ms ve dışa aktarma). İlk kurallarla örnek yayında 15 sarsılma ve
  4 zorunlu geri çekilme çıktı; karelerle bakınca **19'u da** değişim sonrası normal
  hareketti. Artık yalnızca isabetten sonra; sarsılma için kendi denemesi olmadan ve
  kalça ≥ %30 çökerek. Örnek yayında yalnızca knockdown kalıyor. Sarsılma ve geri
  çekilme gerçek bir sarsılma görüntüsüyle doğrulanmadı. Submission tehlikesi (b)'de,
  görünür hasar bayrağı (c)'de.
- **Momentum:** formül ve ağırlıklar aynı; girdiler değiştiği için örnek yayında son
  pay kırmızı %54,4 → %52,0.
- **Kaçan vuruş (3 × 8 sn; R1, R2, nakavt öncesi; kabaca, 0,13 sn arayla kareler):**
  gözle ≈ 34 deneme, tespit ≈ 13 doğru (bir tekme iki kez sayıldı, bir kol tekmeyi
  blokluyordu): kabaca %35–40. Arkadan yakın çekimde ve iç içe değişimde çoğu kaçıyor.
- **Süre:** hareket aşaması 8,2 → 12,6 sn (kinematik 7,5, çıkarım kinematiği 3,8, olay
  0,8, örnekleme 0,5); poz 3091 sn'ye göre ≈ +%0,14.
- **Bilinen sınırlar:** tek yayınla ve aynı yayınla ayar; isabet temkinli (gerçek
  isabetlerin çoğu "blok" ya da "belirsiz" kalıyor); 2B'de eldivenle yüz ayrılamıyor;
  tekme kontrolü (check) ayrı bir sonuç değil; örnek yayında grappling yok (b için
  kullanıcının Khabib–Poirier kaydı, yalnızca yerelde).
- **(a) onayı ve ek işler (kullanıcı kararları, 25 Kasım 2026):**
  - *Kimlik çıkarımıyla görülen vuruşlar* listeye "Kimlik çıkarımı" etiketiyle
    girer (kanıtta `identity_inferred`); sahiplik güvenleri 0,40'la sınırlı olduğu
    için eşiğin altındadır ve **sayımlara, momentuma ve hakem kanıtına girmez**
    (`events.counted`, `export/frames.py`, `model/measured.ts` → `inferredOnly`,
    `judging/evidence.py`). "Kime ait belirsiz" etiketi bunlarda gösterilmez (kendi
    etiketleri var). Hasar sinyali üretmezler. Örnek yayında 3 vuruş (Topuria;
    nakavt kroşesi dahil, 527,43 sn).
  - *Temkinli isabet ayarı kalır* (yukarıdaki eşikler).
  - *Çift sayılan tekme düzeltildi:* aynı bacağın 0,3 sn'den yakın iki hız
    bölümü tek tekmedir (`kick_merge_s`; çift yumruk iki kalır). Örnek yayında
    519,4 / 519,6 sn: Volkanovski'nin tekmesi 16 → 15.
  - *Dirsekler gözle denetlendi:* üçü de (Topuria, 380,4 / 394,6 / 394,8 sn)
    sırtı kameraya dönükken yakın değişimde atılan bükük kollu kısa sol kroşeye
    benziyor; arkadan dirsekle kroşe 2B'de ayrılamıyor. Kural: dövüşçünün burnu ve
    gözleri ölçülemiyor, iki omzu ölçülüyorsa "dirsek" adayı **yumruk** olarak
    kalır (`from_behind` ölçüsü). Örnek yayında artık dirsek yok; 394,6 ile 394,8
    büyük olasılıkla aynı hareket (iki yumruk sayılıyor; bilinen sınır).
  - *Tekmeyi karşılayan kol:* rakip tekme atarken (hızlı ve yükselen bacak) eli
    tekme atan bacağın diz ya da bileğine 0,6 gövde boyu içinde olan "yumruk"
    blok sayılır (`block_reach`). Vuruş olmayan 8 tespitten artık 4'ü eleniyor
    (önce 2): kalanlar Volkanovski'nin kendi tekmesindeki kol savruluşu (2;
    tekme hızı/yüksekliği ölçülemediğinde) ve Topuria'nın yüksek tekmeyi
    karşılayan kolu (2; el bacağa yeterince yakın ölçülmüyor).
  - Örnek yayında (yeniden işlendi): vuruş denemeleri Volkanovski 64 yumruk/diz +
    15 tekme, Topuria 40 + 4 (+3 yalnızca çıkarımla görülen, sayılmayan); isabet
    3 / 3. Olay önbellek anahtarı yeni ayarlarla değişti; `EVENTS_VERSION` 4'te
    kaldı (dal henüz birleştirilmedi; 3a'nın ilk hâliyle işlenmiş bir analiz
    bantsız ama eski olaylarla açılır, karalama kopyası yeniden işlendi).
- **Kaçan vuruşlar dövüşçüye göre (aynı 3 × 8 sn pencere, kabaca):** Volkanovski
  gözle ≈ 20 deneme, ≈ 10 doğru tespit (≈ %50); Topuria ≈ 14, ≈ 3 (≈ %20).
  Vuruş olmayan 8 tespitin 5'i Topuria'da (hepsi Volkanovski'nin tekmesini
  karşılayan kol), 3'ü Volkanovski'de (kendi tekmesindeki kol savruluşu).
  **Topuria sistematik olarak daha çok kaçıyor. Nedeni kamera açısı:** ana kamera
  çoğunlukla Topuria'yı arkadan görüyor. Ölçülebildiği karelerin %35'inde sırtı
  kameraya dönük (Volkanovski %17; R2 penceresinde %62), bilekleri daha az
  ölçülüyor (%81 / %63; Volkanovski %89 / %83). Sırtı dönük dövüşçünün vuruşu
  görüş doğrultusunda gider: 2B'de uzanma ve hız kısalır, bilek kendi gövdesinin
  arkasında kalır. Topuria'nın kısa kroşeleri bu açıda deneme eşiklerine
  ulaşmıyor; Volkanovski'nin uzun jab'ları ulaşıyor.

### Bölüm 4 için notlar (kullanıcı kararları, 25 Kasım 2026)
- **"Belirsiz" vuruşlar sıfır değildir:** sonucu "belirsiz" olan vuruş
  `outcome_confidence` ile olasılıklı sayılsın (isabet "kesin" değil, "olasılıklı"
  katkı). Temkinli isabet ayarı (3a) bu yüzden kalıyor.
- **Hasar sinyalleri seyrek:** örnek yayında yalnızca knockdown (çıkarımla, güven
  0,40) var; sarsılma ve zorunlu geri çekilme 2B'de güvenilir değil. Hakem güveni
  buna göre düşük gösterilsin (D_imm'in çoğu raundda boş kalması "hasar yok"
  anlamına gelmez).
- **Deneme sayısı dövüşçüler arasında eşit ölçülmüyor:** bu yayında Topuria'nın
  denemelerinin ≈ %20'si, Volkanovski'ninkilerin ≈ %50'si yakalanıyor (kamera
  açısı, yukarıda). Ham hacim karşılaştırması (offensive_pace, isabet sayısı)
  kameraya dönük dövüşçüyü kayırır. Motor dövüşçü bazında görünürlüğü (sırtı
  dönük pay, bilek ölçülebilirliği; (b)/(c)'de raunt özelliklerine eklenebilir)
  hesaba katmalı ya da bu durumda güveni düşürmeli. Eski kartlar iki raundu da
  Volkanovski'ye veriyordu; bu yanlılık bunun bir nedeni olabilir.
- **Görünmeyen grappling (kullanıcı kararı, 27 Kasım 2026):** bir rauntta grappling durumu
  "bilinmiyor" payı yüksekse hakem güveni düşer ve raunt "grappling ölçülemedi" diye
  işaretlenir. Görünmeyen grappling, vuruşları görünen dövüşçünün lehine yorumlanmaz: ölçülen
  vuruşlar yalnızca görülebilen (çoğunlukla ayakta geçen) bölümü temsil eder. Khabib–Poirier'de
  "bilinmiyor" payı R1 %63, R2 %78, R3 %76 (3b). **docs/v2-plan.md'ye işlendi** (27 Kasım 2026:
  4.2 adım 1, 4.6 `data_quality`, 4.7 test); veri tarafı gizli rakip çıkarımıyla hazır (aşağıda
  "3b kararlarının uygulanması"): bilinmeyenin "sarılı" tahmin edilen kısmı ve o sırada hangi
  dövüşçünün görüldüğü (görülen dövüşçü üstünlük kanıtı değildir).

### Grappling durumları, kontrol ve baskınlık (v2 Bölüm 3b, 26 Kasım 2026)
Bölüm 3'ün (b) aşaması. Kod: `motion/grappling.py` (kare bazlı durum makinesi, geçiş
olayları, klinç ve aktif kontrol, submission girişimi), `motion/dominance.py` (3.4
ölçümleri, istek anında), `motion/damage.py` (submission tehlikesi), `motion/events.py`
(bağlantı), `motion/series.py` (ortak dizi yardımcıları). Ayarlar `MotionSettings`'te (olay
önbellek anahtarına girer) ve `FeatureSettings`'te (istek anında; hiçbir anahtara girmez).
Şema 1.12.0, `EVENTS_VERSION` 5; `MOMENTUM_VERSION` 4'te kaldı (formül ve ağırlıklar aynı;
olay anahtarı değiştiği için momentum da yeniden hesaplanır). Poz, takip hazırlığı, kimlik,
kamera ve yayın önbellekleri değişmedi: sürüm 4 analizleri `events_outdated` bandıyla
açılır, "Yeniden işle" yalnızca olayları ve momentumu hesaplar.
- **Durumlar:** her karede DISTANCE, CLINCH, GROUND_RED_TOP, GROUND_BLUE_TOP, SCRAMBLE; bir
  dövüşçü ölçülemiyorsa ya da iki dövüşçünün görünür boy oranı olağan oranının 2 katından
  fazla sapıyorsa (kimliklerden biri başka birinde, ör. seyircide) "bilinmiyor": tahmin
  edilmez. Yerde: biri ya da ikisi "yerde" (3a tanımı) ve yakınlar; gövde merkezi diğerininkinden
  0,25 gövde boyu yukarıda olan üsttedir, ayrılamıyorsa SCRAMBLE. Biri yerde, diğeri uzaktaysa
  kimse grappling yapmıyor: DISTANCE. Dik duran rakibinin bacaklarına eğilmiş (kalçası yerde
  değil) dövüşçü ayakta grappling'dir: CLINCH. Pozisyon yalnızca üst / alt; guard, mount, sırt
  ayrılmıyor.
- **Klinç ancak tutuşmayla:** yalnızca mesafe kuralı (≤ 1,3 gövde boyu) örnek yayında 18
  "klinç" (≈ 40 sn) buldu; karelerle bakınca biri hariç hepsi cep mesafesinde vuruş değişimi
  ya da 2B'de üst üste görünen (derinlikte ayrı) dövüşçülerdi. Artık ayrıca (1) ölçülebilen
  karelerin en az yarısında bir dövüşçünün bileği rakibin gövde çizgisinin 0,35 gövde boyu
  içinde (bilek ölçülemiyorsa kalçalar ≤ 0,9) ve (2) iki dövüşçünün görünür boy oranı videodaki
  olağan oranının %20 yakınında (aynı derinlik) olmalı. Dirsek, kafa ve uyluk hedefleri
  denendi: 2B'de korumadaki ve bel hizasındaki eller rakibe hep o kadar yakın görünüyor,
  ayırmıyor. Örnek yayında 2 klinç kaldı (4:38,8 ve 6:24,6; ilki karelerde açıkça boyun tutuşu).
- **Titreşime karşı:** klinç ancak 1,3 + 0,15 gövde boyunun ötesinde biter; aynı iki durum
  arasındaki ölçülemeyen bölüm o durum sayılır (ayakta 1 sn'ye, yerde 2,5 sn'ye kadar; güveni
  yarıya iner); 0,6 sn'den kısa bir durum komşularına katılır ya da iki yer durumu arasında
  SCRAMBLE olur; 1,5 sn'den kısa ve iki yanı mesafe olan klinç mesafedir.
- **Geçişler:**
  - *takedown:* ayakta durumdan 4 sn içinde yere, düşen alttayken, öncesinde yakın temas
    (klinç ya da ≤ 1,2 × klinç mesafesi, en az 0,5 sn) ve knockdown değilse. Saldıran ≥ 3 sn
    üstte kalırsa isabetli; rakip daha önce kalkar ya da üste çıkarsa `brief` (güven ≤ 0,45,
    momentum eşiğinin altında); kayıt/ölçüm 3 sn dolmadan biterse `brief` boştur. Kendi seviye
    değişimi altında biten dövüşçünün üstündeki rakip (sprawl) takedown yapmış sayılmaz. 3a'nın
    "yakın temastan sonra düşüş" kuralı yalnızca üst pozisyon ölçülemediğinde ve düşen
    gerçekten zemine (kalça) indiyse, düşük güvenle yedek olarak kalır.
  - *takedown_attempt:* rakibe yakınken omuzları rakibinkinin 0,3 gövde boyu altına iner,
    kalçası ayaktaki yüksekliğinin %85'ine iner ya da gövdesi 35° öne eğilir; en az 0,5 sn,
    ayaktan başlar, en az 0,2 sn klinç mesafesine ulaşır (mesafedeki eğilme/kaçış deneme
    değildir); rakip düşmezse "olası" deneme (güven ≤ 0,5). 1,5 sn'den yakın iki deneme
    birdir; yumrukla birlikte 0,6 sn'den kısa eğilme deneme değildir.
  - *reversal:* iki üst pozisyon da ≥ 1,5 sn, aradaki karmaşa ≤ 3 sn.
  - *get_up:* alttaki ayağa kalkar (`from_bottom`). 3a'nın "Ayağa kalktı" duruş değişimi artık
    yalnızca dövüşçü gerçekten zemine inmişse (kalça yerde, en az 0,3 sn) ve rakibi o sırada
    ölçülüyorsa `get_up` olur. Üstteki dövüşçünün doğrulması, klinçte derin eğilip doğrulma
    ve rakibi gizliyken kalkma kalkma değildir. Aynı nedenle sayılmayan "Yere indi" duruş
    değişimi de kalça zemine inmeden çıkmaz (knockdown kuralı değişmedi).
  - *submission_attempt:* bir kolun ön kolu (eldiven dahil) rakibin boynunun 0,25 gövde boyu
    içinde ve rakibin başı saldıranın omuz merkezinin 0,75 içinde, ayakta değilken (klinç ya
    da yer), en az 3 sn. "Olası", güven ≤ 0,4. Klinçteki boyun tutuşu aynı görünür (örnek
    yayında 4:40'ta 2 sn: 2 sn eşiğinde orada bir "submission" çıkıyordu, 3 sn'ye çıkarıldı).
    Üçgen ve eklem kilitleri üretilmiyor (2B'de ayrılamıyor).
- **Kontrol:** yer kontrolü = üstte geçen süre (`ground_control` olayları, en az 1 sn); klinç
  kontrolü ayrı alanda, düşük güvenli (≤ 0,35): klinçte ikiliyi rakibin sırtına doğru süren
  (≥ 0,3 gövde boyu/sn, ≥ 0,3 sn) son dövüşçü, diğeri geri sürene kadar (kafes ölçülmüyor;
  "rakibi kafese yaslama" böyle tahmin ediliyor); aktif kontrol = kontrol sırasında kontrol
  edenin vuruş denemesinin 1 sn öncesinden 2 sn sonrasına kadar ya da submission girişimi
  boyunca geçen süre (`ground_control.measures.active_s`, `FighterEventCounts.active_control_s`
  / `clinch_control_s`). Kalkarken kol hareketi (kendisi az önce yerdeyken ve üstte değilken)
  yerde vuruş sayılmaz.
- **3.4 ölçümleri** (`dominance.measure`, herhangi bir kare aralığı; dışlanan bölümler dövüş
  süresi değil; "Kime ait belirsiz" olaylar kimsenin değil; her biri değer + güven): tek taraflı
  süre (ofansta — deneme, takedown/submission girişimi ya da aktif kontrol — ve ölçülen rakip
  hiçbir şey denemiyor), ofansif tempo (önemli deneme + takedown/submission denemesi +
  kombinasyon, ölçülen dakikada), etkili süre payı (aktif kontrol, tek taraflı süre, isabetli
  vuruş çevresi / dövüş süresi), saldırganlık (dakikada deneme, kombinasyon, mesafe kapatıp
  saldırma; referans hızlara göre 0–1), alan kontrolü (Baskı, İlerleme / geri çekilme, klinç
  sürme, yerde üstte kalma, değişimleri başlatma; ölçülebilen bileşenler üzerinden ağırlıklı
  0–1; oktagon merkezi "ölçülmedi"). Ağırlıklar ve referans hızlar `FeatureSettings`'te,
  Bölüm 6'da kalibre edilecek. Güvenler ölçülen süre payıyla ve dedektörün kaçırdığı denemeler
  yüzünden ≤ 0,6 (alan kontrolü ≤ 0,5). Bir raunt birkaç milisaniyede hesaplanıyor. API ve
  arayüz (c)'de `RoundFeatures` ile.
- **Görünürlük sinyalleri (Bölüm 4 notu için):** 10 Hz'te dövüşçü başına sırtı kameraya dönük
  mü (`facing_away`) ve bileklerinin ölçülme payı (`wrists_measured`); (c)'de raunt
  özelliklerine girecek.
- **Sözleşme:** `EventType` + `takedown_attempt`, `reversal`, `get_up`, `submission_attempt`;
  `FightEvent.brief`; yeni kanıtlar (`close_contact`, `level_change`, `top_position`,
  `position_change`, `neck_wrap`, `escape_fade`); `GrapplingState` ve `MotionTimeline.phase`;
  `FighterSignals.facing_away` / `wrists_measured`; `FighterEventCounts` + takedown denemesi,
  kısa takedown, ters çevirme, kalkma, submission girişimi, klinç ve aktif kontrol;
  `EventsSummary.phases`. Kare dizileri (`grappling`, `grappling_conf`, `clinch_by`) olay
  önbelleğinde; eski girdiler onlarsız okunur (boş). Ortak `frame-metrics.json` yalnızca şema
  sürümü ve yeni boş alanlar için yeniden üretildi (sayılar aynı).
- **Arayüz (asgari; Bölüm 5 yeniden kuracak):** yeni olay adları ve filtre çipleri, zaman
  çizelgesinde küçük içi boş işaretler ve açıklaması, kısa takedown için "Kısa" etiketi. Durum
  bandı henüz gösterilmiyor (`MotionTimeline.phase`'de hazır).
- **Örnek yayında (Topuria–Volkanovski, karalama kopyası):** vuruş sayıları, isabetler, önemli
  vuruşlar, knockdown ve vuruş fazları sürüm 4 ile birebir aynı; yeni: 2 klinç (≈ 6 sn).
  Topuria'nın nakavttan sonra rakibinin üstüne diz çöküp kalkmasının iki bilgi olayı ("Yere
  indi (rakip zaten yerdeydi)", "Ayağa kalktı") artık çıkmıyor. Takedown, deneme, ters
  çevirme ve submission yok (ilk eşiklerle çıkan 3 deneme ve 1 submission karelerde vuruş
  değişimi ve klinç tutuşuydu).
- **Khabib–Poirier (kullanıcının kaydı, yalnızca yerelde; karalama işi 931d7565):** 15:46,
  1080p30, 28 359 kare; poz 5419 sn (≈ 90 dk). Raunt tespiti R1 ve R2'yi doğru buldu; R3'ün başı 11 sn
  geç (ilk 11 sn saati sponsor grafiği kapatıyor; tespit ilk okumayı (4:49) başlangıç sayıyor),
  karalama işinde elle düzeltildi (R3 başı kare 19720). **Bulgu: gerçek grappling ölçülemiyor.**
  Klinç ve yerde poz modeli iç içe geçmiş iki dövüşçüden yalnızca birini (çoğunlukla üstteki
  Khabib'i) buluyor; NMS 0,7 → 0,95 denendi (`local/bolum3b/tools/nms_probe.py`): ek kutular
  yalnızca aynı kişinin kopyası, alttaki dövüşçü hiç çıkmıyor (eşik değil, model sınırı).
  Kimlik katmanı bu yüzden Poirier'i raundlarda %43 / %69 / %73 "belirsiz" bırakıyor (R2'de
  115 sn kesintisiz); iki dövüşçünün birlikte ölçüldüğü kare payı %24–39. Sonuç: videonun
  %77'si "bilinmiyor"; ölçülen grappling ≈ 4,5 sn Khabib üstte (karelerde doğru) ve 2,6 sn
  klinç. 12 kontrol karesi (sistemin etiketini görmeden): 5 mesafe karesinin 4'ü doğru, 1'i
  "bilinmiyor"; grappling olan 7 karenin 6'sı "bilinmiyor", 1'i yanlış "mesafe" (kırmızı kimlik seyircideydi; boy
  oranı koruması bundan sonra eklendi, artık "bilinmiyor"). İlk kurallarla çıkan yanlış
  olaylar (Poirier'e takedown, Khabib'e 3 "kalkma" ve 2 "Yere indi") klinçte derin eğilen
  Khabib'in birleşik iskeletinden geliyordu; zemine inme ve rakibi ölçülme şartlarıyla
  kalktı. Kalan olaylar: 2 yer kontrolü (doğru), 1 olası takedown denemesi (Poirier'in alçak
  dalışı, makul), 1 klinç ve 12:48'de sırt alırken Khabib'in yere inmesi (doğru).
- **Süre (aynı makinede, eski ve yeni kodla; ölçümler bu oturumda gürültülü):** olay + örnekleme
  2,4 → 6,8 sn (örnek yayın), 4,9 → 6,6 sn (Khabib–Poirier); kinematik değişmedi. Poz süresine
  göre < %0,2.
- **Bilinen sınırlar:** grappling'de alttaki/arkadaki dövüşçü poz modelince görülmüyor (yukarıda);
  yerde pozisyon yalnızca üst / alt; kafes ve oktagon merkezi ölçülmüyor; submission yalnızca
  "olası" boyun sarma; 2B'de derinlik ayrımı boy oranıyla kaba; eşikler bir yayın ve sentetik
  sahnelerle ayarlandı.
- **(b) onayı ve kararlar (kullanıcı kararları, 27 Kasım 2026):** (b) onaylandı (commit
  `92d5a13`). Aşağıdakiler o oturumda uygulanmadı; ertesi oturumda uygulandı (bir sonraki başlık,
  "3b kararlarının uygulanması"):
  - *Gizli rakip çıkarımı:* evet. Bir dövüşçü görünmüyorken az önce rakibine sarılı olduğu
    biliniyorsa o an ayrı ve açıkça etiketli bir tahmin olur ("Kimlik çıkarımı" gibi), düşük
    güvenle işaretlenir ve ölçülmüş gibi gösterilmez. Sayımlara, kontrol süresine ve momentuma
    girip girmeyeceği o oturumda kararlaştırılır (3a'da kimlik çıkarımıyla görülen vuruşlar
    girmiyor).
  - *Büyük poz modeli:* indirme izni verildi, yalnızca hızlı bir deneme için. Aynı grappling
    karelerinde (≈ 50 kare; `local/bolum3b/tools/nms_probe.py`'deki karelerle başlanabilir)
    alttaki dövüşçü görünüyor mu, kare başına süre ne kadar artıyor. Tüm video yeniden
    işlenmez; varsayılan model (`yolo26s-pose`) ve `KEY_SCHEMA` değişmez. Sonuç iyiyse büyük
    modeli yalnızca "bilinmiyor" ve sarılma karelerinde çalıştırma fikri değerlendirilir.
  - *Raunt başlangıcı (Bölüm 2a kuralı):* evet. Saati grafik kapatınca raunt başı ilk saat
    okumasından geriye hesaplanır; kaynağı ayrı işaretlenir ve güveni biraz düşük olur
    (Khabib–Poirier R3: ilk okuma 4:49, gerçek başlangıç 11 sn önce).

### 3b kararlarının uygulanması (27 Kasım 2026)
Kod: `motion/grappling.py` (`hidden_opponent`, `hidden_events`), `motion/events.py`, `motion/store.py`,
`broadcast/clock.py`; ayarlar `MotionSettings.hidden_*` (olay anahtarına girer) ve
`BroadcastSettings.start_extrapolate_max_s` / `extrapolated_start_factor`. Şema 1.13.0,
`EVENTS_VERSION` 6 (`EVENTS_SINCE` 6: sürüm 5 analizleri bantla açılır, "Yeniden işle" olayları ve
yayın aşamasını yeniden hesaplar), `BROADCAST_VERSION` 4 (bant yok: fark yalnızca saati raunt başında
kapalı kalan rauntlar). Poz, takip hazırlığı, kimlik, kamera ve `KEY_SCHEMA` değişmedi; momentum
formülü aynı.
- **Gizli rakip çıkarımı (`hidden_grappling`):** sarılınca poz modeli iki dövüşçüye çoğunlukla tek
  iskelet veriyor; biri ölçülemiyor ve durum "bilinmiyor". Bilinmeyen bir bölümde yalnızca bir
  dövüşçünün ölçüldüğü karelerde ayrı bir tahmin yapılır. Kanıt: durum bilinmez olduğu anın ±1 sn
  çevresinde iki dövüşçü ≤ 2,2 gövde boyu yakın ya da hemen öncesinde sarılı (bir dalış ≈ 2 gövde
  boyundan başlıyor), ve görünen dövüşçünün yerde olduğu her kare (bir dövüşçü tek başına uzun süre
  yerde kalmaz). 10 sn hiçbir şey tahmin edilemezse (yakın çekim, ikisi de kayıp) bölüm bölünür;
  sonraki parça yalnızca "yerde" kanıtıyla sürer. Yakınlık görülen parçada ayaktaki kareler kanıta en
  çok 30 sn uzaklıkta tutulur; yakınlık görülmeyen parçada ayaktaki kareler tahmin edilmez. Her parça
  en az 4 sn sürmeli (örnek yayında canlı değişimlerde bir dövüşçünün diğerini kapatması en çok
  ≈ 3,4 sn). ≤ 2,5 sn'lik iki tarafı ölçülmeyen boşluklar köprülenir.
  - *Ayakta mı yerde mi söylenmez:* kör kare denetiminde (sistemin kararını görmeden, 36 kare)
    tahmin edilen 24 karenin **24'ünde dövüşçüler gerçekten sarılıydı**, ama birleşik iskeletin
    duruşundan çıkan "ayakta / yerde" ayrımı 24'ün 11'inde yanlıştı. Bu yüzden tahmin `tied_up`
    ("sarılı"; yeni `GrapplingState`); yalnızca bilinmeyen bölümün iki yanında aynı sarılı durum
    ölçüldüyse (ör. iki yanda "yerde kırmızı üstte") o durum taşınır. Görülen dövüşçü üstte sayılmaz
    (model bazen alttakini gösteriyor: R1 3:17'de görünen Poirier'di).
  - *Sayılmaz:* ayrı olay türü (`hidden_grappling`, kanıt `opponent_hidden`), ayrı kare dizileri
    (`grappling_hidden`, `_conf`, `_seen`), 10 Hz `MotionTimeline.phase_hidden`,
    `PhaseTimes.hidden_s`. Güven ≤ 0,35 × görünen dövüşçünün kimlik güveni. Sayımlara, kontrol
    süresine, momentuma, hakem kanıtına, 3.4 ölçümlerine girmez (tüketiciler olay türünü açık
    listelerle süzüyor; testler bunu sabitliyor). Ölçülen durum dizisi hiç değişmez. **Kullanıcı
    kararı (4 Aralık 2026):** sayımlara, kontrol süresine ve momentuma girmez; Bölüm 4'te yalnızca
    "grappling ölçülemedi" bayrağı ve hakem güveni için kullanılır (3a'daki kimlik çıkarımıyla aynı
    yaklaşım).
  - *Arayüz (asgari):* olay listesinde "Görünmeyen grappling (tahmini)" ve "Gizli rakip çıkarımı"
    etiketi (açıklamalı), zaman çizelgesinde iki şeritte kesikli çerçeve ve açıklaması.
  - *Khabib–Poirier (karalama işi 931d7565, yeniden hesap):* raunt içindeki "bilinmiyor" süresinin
    R1'de 102 / 183 sn'si (%55), R2'de 74 / 227 sn'si (%32), R3'te 13 / 96 sn'si (%13) "sarılı"
    tahmin edildi (R1'de 5 sn'si iki yandan taşınan "kırmızı üstte"); 13 parça. Kalan bilinmeyen
    çoğunlukla iki dövüşçünün de ölçülemediği yakın çekimler. Tahmin edilmeyen 12 bilinmeyen karenin
    6'sında da sarılıydılar, 5'i karar verilemeyen yakın çekim, 1'i ayrık: kural temkinli. Maç sonrası
    (dışlanan bölüm) 11,5 sn "sarılı" tahmini kalıyor (Khabib'in diz çöktüğü ve tekrarlarda yerde
    olduğu kareler); ilk kuralda kutlama boyunca ayakta tahmin sürüyordu, bölme ve 30 sn sınırı bunun
    için eklendi. Ölçülen sayımlar ve kontrol değişmedi (Khabib yer kontrolü 4,47 sn).
  - *Topuria–Volkanovski:* raunt içinde tahmin yok; raunt arasında (dışlanan bölüm, 5:13) 4,5 sn'lik
    tek parça.
  - *Bilinen sınırlar:* kimlik katmanı bir dövüşçüyü ayrık dururken uzun süre bulamazsa (benzer
    şort) yakınlıktan sonraki 30 sn içinde yanlış "sarılı" tahmini çıkabilir; sarılmanın bittiği an
    gecikmeli (rakip ayrılıp tekrar tanınana kadar). Tek kayıtla ayarlandı.
- **Raunt başı saatten geriye (Bölüm 2a kuralı):** ilk okuma tepeden 6 sn'den fazla, 20 sn'ye kadar
  aşağıdaysa başlangıç ilk okumadan geriye hesaplanır, `RoundSegment.start_extrapolated_s` (ilk okumaya
  kadar geçen süre) ile işaretlenir ve güveni × 0,85 olur (okuma yoğunluğu saatin okunabildiği kısım
  üzerinden). O an videodan önceyse (kayıt raunt içinde başlıyor), önceki rauntla çakışıyorsa ya da
  arada bir logo geçişi varsa (yayın rauntun içine dönmüş) geriye hesaplanmaz; o anın hemen önündeki
  (≤ 1 sn) logo geçişi rauntu başlatan geçiştir. Arayüzde raunt satırında "başı saatten geriye
  hesaplandı (N sn)" ve açıklaması. **Khabib–Poirier R3:** ilk okuma 670,0 sn'de 4:48; saat şeridi
  12 sn grafik altında (scorebug eşleşmesi ≈ 0), 655,9–657,3 sn'de logo geçişi. Yeni başlangıç
  657,5 sn = kare 19706 (elle düzeltilen kare 19720 = 658,0 sn; fark 0,47 sn, 14 kare), güven 0,60 → 0,51, işaret 12,5 sn. Örnek yayın ve
  sentetik tekrar klibinde rauntlar değişmedi. 20 sn sınırı: yayının bir rauntun içine sert kesimle
  (logo geçişsiz) geç dönmesini raunt başı sanmamak için; daha uzun kapalı saat kısmi raunt kalır.
- **Büyük poz modeli denemesi:** `yolo26x-pose.pt` (126 242 553 bayt, ultralytics/assets v8.4.0,
  GitHub'ın yayımladığı SHA-256 ile doğrulandı) yalnızca `local/bolum3b/models/` altına indirildi
  (git'e girmez, `local/` ile silinir); uygulamanın modeli (`yolo26s-pose`), model kayıt defteri ve
  `KEY_SCHEMA` değişmedi, hiçbir önbelleğe yazılmadı. 50 kare: `nms_probe.py`'nin 9 karesi + gizli rakip
  tahmininin karelerinden zamana yayılmış 41 kare; aynı ayarlar (imgsz 640, conf 0,25, iou 0,7,
  batch 4, CPU). Gözle sayım (`local/bolum3b/out/bigpose-*.jpg`, `bigpose-visual.json`): ikinci
  dövüşçüyü kullanılabilir iskeletle (≥ 6 gövde eklemi) yolo26x ≈ 15–17 karede, yolo26s ≈ 5–9 karede
  buluyor; x, s'nin bulduğu 4 karede kaybediyor; ikisi birden 3 karede. Kazanç çoğunlukla ayaktaki
  klinçte ve alttakinin bacakları göründüğünde; alttakinin gövdesi kapalı yer karelerinde ve yakın
  çekimlerde ikisi de bulamıyor; bulunan ikinci iskeletlerin çoğu kısmi (üst gövde ya da bacaklar).
  Otomatik sayım (s 28, x 34) seyircileri ve hakemi de saydığı için kullanılmadı. Süre: s 0,16, x 1,09
  sn/kare (6,6 kat). *Değerlendirme:* yalnızca bilinmeyen karelerde çalıştırmak Khabib–Poirier'de
  ≈ 15 200 kare × 1,09 sn ≈ 4,6 saat, yalnızca gizli rakip tahmini karelerinde ≈ 5 700 kare ≈ 1,7 saat
  ekler (tüm poz geçişi 1,5 saat); kazanç tahmin edilen karelerin ≈ üçte biri, kimlik katmanının o
  kısmi iskeletleri Poirier olarak tanıyıp tanımayacağı ayrıca belirsiz. **Kullanıcı kararı (4 Aralık
  2026):** büyük model şimdi entegre edilmez; `yolo26l` denemesi de yapılmayacak. GPU'lu bir makinede
  (orada x'in ek süresi küçük) ya da ileride yeniden değerlendirilebilir; o zaman bu 50 kare ve
  `local/bolum3b/tools/big_pose_test.py` aynı karşılaştırmayı tekrarlar (`local/` Bölüm 3 sonunda
  silinirse ızgaralar ve model dosyası da gider; sonuçlar bu notta).

### Raunt özellikleri ve düzeltme katmanı (v2 Bölüm 3c, 4 Aralık 2026)
Bölüm 3'ün (c) aşaması (plan 3.5–3.6; 16 Kasım planı ve 17 Kasım yanıtları). Kod:
`fight_analyzer/corrections.py` (düzeltmelerin tek uygulandığı yer), `fight_analyzer/features.py` (raunt özellikleri
ve raunt tablosu), `contracts/corrections.py`, `contracts/features.py`, `jobs/store.py` (tablo, takas),
`api/routes/jobs.py` (uçlar), `pipeline/scoring.py`, `pipeline/export.py`, `export/frames.py` / `files.py`; ön yüzde
`model/corrections.ts`, `model/features.ts`, `features/result/CorrectionDialog.tsx`, `FeaturesPanel.tsx`.
Şema 1.14.0, `FEATURES_VERSION` 1, iş veritabanı göçü 3 (`corrections` tablosu, API ya da raunt tablosu açılınca
kendiliğinden). Poz, takip hazırlığı, kimlik, kamera, olay (`EVENTS_VERSION` 6), yayın ve momentum
(`MOMENTUM_VERSION` 4) önbellekleri değişmedi: yeniden işleme gerekmez. Momentum anahtarına düzeltme özeti yalnızca
düzeltme varsa girer (düzeltmesiz analizlerin anahtarı aynı kaldı). Planın tablosundaki "MOMENTUM_VERSION 5"e gerek
olmadı: formül aynı, girdi farkı anahtarda.
- **Düzeltme katmanı:** türler: sil ("olay değil"), sahibini değiştir (ya da "Kime ait belirsiz" bir olayın sahibini
  onayla), sonuç ve hedef bölge (vuruşlar), eksik olay ekle (vuruşlar, knockdown, takedown ve denemesi, ters çevirme,
  ayağa kalkma, submission girişimi, süresiyle yer kontrolü), görünür hasar işareti. Ayrı tabloda saklanır; önbellekteki
  tespit hiç değişmez. Her olay için her türden bir düzeltme: aynı türden yenisi eskisinin yerine geçer; "Geri al"
  düzeltmeyi siler. Düzeltme olayı kimliğiyle, bulamazsa aynı tür ve aynı (tespit edilen) dövüşçüyle ±0,35 sn içinde
  bulur (yeniden işlemeden sonra kimlikler değişebilir); bulamazsa silinmez, "karşılığı bulunamayan" olarak listede
  kalır ve hiçbir şeyi değiştirmez. API referansı her zaman tespit edilen olaydan yeniden kurar.
  - *Etkin olay listesi tek yerde:* `corrections.apply` → `features.prepare` (ardından raunt çıktı düşüşleri). Yan
    panel ve MP4/CSV sayımları, raunt özellikleri, AI kartları (`/scorecards`, 4c'den beri `/judging`), momentum ve dışa aktarma aynı listeyi
    kullanır (17 Kasım yanıtı 2). `GET /events` silinenleri `deleted` ile listeler (üstü çizili, sayılmaz, efekt yok),
    eklenenler `user_added`, değişenler `detected` (tespit edilen sahip, sonuç, bölge) taşır.
  - *Hasar sinyalleri olayı izler:* silinen olayın sinyali gider; isabeti kaldırılan vuruşun isabet isteyen sinyalleri
    (ağır kafa vuruşu, sarsılma, zorunlu geri çekilme) gider; isabet yapılan vuruşa sinyal uydurulmaz (ölçülmüş tepki
    yok); sahibi değişen olayın sinyali yeni sahibe geçer. Eklenen knockdown kendi knockdown sinyalini getirir
    (şiddet 0,8, güven 1). Görünür hasar kümülatif sinyaldir (şiddet 0,5 sabit, güven 1; Bölüm 6 ağırlıklarla
    birlikte ayarlanır). Yer kontrolü düzeltmeleri kare bazlı grappling durumuna da işlenir (silinen bölüm
    "bilinmiyor", sahibi değişen öbür dövüşçü üstte, eklenen bölüm o dövüşçü üstte): baskınlık, alan ve aktif kontrol
    bunu okur.
  - *Uçlar:* `GET/POST /jobs/{id}/corrections`, `DELETE /jobs/{id}/corrections/{cid}`. Analiz işlenirken 409; POST ve
    DELETE momentumu aynı istekte yeniden hesaplar (`_refresh_momentum`, düzeltme özeti değişince de çalışır).
    İşçinin momentum aşaması düzeltmeleri depodan okur. Dışa aktarma isteği düzeltmeleri anlık görüntüye kopyalar; JSON
    `corrections` ve `features` (tüm maç + rauntlar) içerir.
  - *Taraf değiştirme:* düzeltmeler `swap_corners` ile aynı işlemde kişiyle taşınır (dövüşçü kimlikleri ve
    referanstaki `-a-`/`-b-` harfi). Test: iki kez takas başa döner.
- **"Kime ait belirsiz" ayrımı (16 Kasım kararı):** bu olaylar artık yan panel sayımlarına, MP4/CSV sayaçlarına ve
  raunt özelliklerine girmez; kendi sayısı var (kapsam satırında "Kime ait belirsiz: N olay — sayımlara girmedi",
  CSV'de `unattributed_events`, özelliklerde `unattributed`). Ortak `frame-metrics.json` bir belirsiz ve bir silinmiş
  olayla yeniden üretildi; iki taraf da aynı sayıyı veriyor. Sonuç: belirsiz bir yer kontrolü de kimsenin sayılmaz.
  Khabib–Poirier'de Khabib'in yer kontrolü 4,47 → 1,27 sn (3,2 sn'lik bölümde kimlik güveni 0,48). Örnek yayında R2'de
  3 belirsiz olay (Topuria'nın nakavt öncesi "kimlik çıkarımı" vuruşları; zaten sayılmıyordu). Onaydan sonra
  (kullanıcı kararı, 4 Aralık 2026) Aşama 9 hakem motoru da aynı kurala geçti: belirsiz olaylar (yer kontrolü dahil)
  kartlarda kimsenin değil ve önemli anlara girmez (`judging/evidence.py`, test `test_judging.py`).
- **Raunt özellikleri (`RoundFeatures`):** dövüşçü başına vuruş (deneme / isabet / blok / ıska / belirsiz, isabet
  oranı, önemli vuruşlar ve hedef bölgeye göre, knockdown), verdiği hasar (anlık ve kümülatif skor = şiddet × güven
  toplamı, türlere göre sayı, sinyal kimlikleri; hakem ağırlığı değildir), grappling (takedown ve deneme, kısa
  takedown, yer / klinç / aktif kontrol, tehlikesiyle submission girişimleri, ters çevirme, kalkma), baskınlık ve süre
  ile son çare kriterleri (`dominance.measure`, güvenleriyle), görünürlük (sırtı dönük pay, bilek ölçülme payı;
  25 Kasım Bölüm 4 notu), veri kalitesi (ölçülebilir süre payı, ortalama olay güveni, belirsiz olay sayısı); kapsam
  başına faz dağılımı (gizli rakip tahmini dahil), belirsiz grup, kapsamdaki düzeltme sayısı. Kapsamlar: raunt, tüm
  maç, oynatma anına kadar (`until_frame`). Dışlanan bölümler hiçbirinde dövüş süresi değil. Oynatma anı kapsamında
  süren sinyal (çıktı düşüşü) ancak bittiyse sayılır.
  - *Önbellek:* kapsamın girdilerinin (dokunan olaylar, sinyaller, dışlanan bölümler, ayarlar, olay anahtarı) özeti
    anahtardır; API sürecinde bellekte (256 kayıt). Bir düzeltmeden sonra yalnızca o raunt ve tüm maç yeniden
    hesaplanır (testle ve Khabib–Poirier'de denendi: R2'ye işaret → R1 ve R3 önbellekten).
  - *Arayüz:* "İstatistikler" sekmesi (StatPair; R1…Rn, Tüm maç, Şu ana kadar). Şu ana kadar kapsamı API'den
    (17 Kasım yanıtı 4): oynarken saniyede en çok bir istek, durunca ya da sarınca tam kare; yeni istek eskisini iptal
    eder, yalnızca son yanıt gösterilir. Güveni 0,5'in altındaki değerler "belirsiz" işaretli; hasar, klinç kontrolü ve
    submission satırları hep işaretli.
- **Olay listesi (asgari; Bölüm 5 yeniden kuracak):** her olayın yanında "Düzelt" (sahibi, sonuç, hedef, "Olay değil
  (sil)", uygulanan düzeltmeler ve "Geri al"); başlıkta "Olay ekle" ve "Görünür hasar" (oynatma anına). Etiketler
  "Düzeltildi" (açıklamada tespit edilen değerler), "Kullanıcı ekledi", "Silindi". Karşılığı bulunamayan düzeltmeler
  listenin altında. Demo modunda düzeltme yok. İki temada denetlendi.
- **Raunt tablosu (`python -m fight_analyzer.features <iş>`, FA_DATA_DIR):** önemli vuruş isabet / deneme, KD,
  takedown isabet / deneme, yer kontrolü, belirsiz olay sayısı (karalama kopyası; ayar seti, doğruluk değildir;
  Bölüm 6'da resmi istatistikle karşılaştırılacak):

  | Kayıt | Kapsam | Kırmızı önemli vuruş | Mavi önemli vuruş | KD (K/M) | TD (K/M) | Kontrol (K/M) | Belirsiz |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | Volkanovski–Topuria | R1 | 2/45 | 1/21 | 0/0 | 0/0, 0/0 | 0/0 | 0 |
  | | R2 | 1/34 | 2/23 | 0/1 | 0/0, 0/0 | 0/0 | 3 |
  | Khabib–Poirier | R1 | 0/9 | 0/12 | 0/0 | 0/0, 0/0 | 1,3 sn / 0 | 2 |
  | | R2 | 1/21 | 0/16 | 0/0 | 0/0, 0/1 | 0/0 | 2 |
  | | R3 | 1/11 | 0/5 | 0/0 | 0/0, 0/0 | 0/0 | 0 |

  Resmi istatistiklerle (ör. Khabib–Poirier'de çok sayıda takedown ve dakikalarca kontrol) büyük fark beklenir:
  grappling'in çoğu ölçülemiyor (3b) ve vuruşların ≈ %35–50'si yakalanıyor (3a).
- **Süre (bu makinede, karalama sunucusu):** raunt başına özellik 0,3–4 ms, tüm maç 2–8 ms (önbellekten < 2 ms);
  `GET /features` uçtan uca 35–50 ms (ilk), 15–25 ms (sonra); düzeltme POST / DELETE (momentum dahil) 0,09–0,10 sn.
  Analiz süresine etkisi yok: işçide yalnızca momentum aşaması düzeltme tablosunu okuyor; özellikler istek anında.
- **Karalama verisi:** Volkanovski–Topuria karalama kopyası (80b67cce, `local/fa-data`) olay sürümü 6 ile yeniden
  işlendi (önceden 5'teydi); denemedeki düzeltmeler geri alındı (iki işte de düzeltme yok).
- **Bilinen sınırlar:** görünür hasar şiddeti sabit; eklenen vuruşa hasar sinyali eklenmez; klinç, duruş değişimi ve
  gizli rakip tahmini düzeltilemez (sayılmıyorlar); görünür hasar işareti olay listesinden (raunt kartı Bölüm 5'te);
  bir düzeltmeyle tüm maç kapsamı da yeniden hesaplanır (birkaç ms).

### Hakem motoru: ABC 2025 (v2 Bölüm 4, 4 Aralık 2026)
Bölüm 4 üç aşamada yapılıyor: (a) fark raporu ve raunt puanlama kuralları, (b) üç hakem, belirsizlik
(Monte Carlo) ve maç sonucu, (c) API, arayüz ve dışa aktarma. Dal `v2/bolum-4`; aşama başına commit,
merge/push kullanıcının sözüyle. Eski Aşama 9 motoru (c)'ye kadar arayüzü beslemeye devam eder, (c)'de
kalkar (tek puanlama sistemi).

**Plana kullanıcı yanıtları (4 Aralık 2026):**
1. Yayının sonuç grafiğini OCR ile okumak bu bölümde yok; bitiş önerisi mevcut sinyallerle kurulur
   (gelecek iş, "Kalan işler").
2. "Yüksek" güven düzeyi Bölüm 6 doğrulamasına kadar kapalı: düzey en fazla "Orta", olasılık yine
   gösterilir.
3. Resmi kartlar: Topuria–Volkanovski R1'i üç hakemin üçü de Volkanovski'ye verdi; o rauntta önemli
   vuruş isabeti (UFC istatistikleri) Volkanovski 26, Topuria 15. Khabib–Poirier için raunt kartı yok;
   yalnızca yöntem, raunt ve zamanla karşılaştırılır (submission, R3 2:06).
4. 10-8'in (a) yolu ayrıca raunt marjı ≥ 0,25 ister; değer ağırlık dosyasında, Bölüm 6'da kalibre edilir.
5. `/scorecards` → `/judging`, dışa aktarılan JSON'da `scorecards` → `judging`; CLAUDE.md'deki
   "Puanlama yeri" maddesi ve belgeler (c)'de buna göre güncellenir.
- Ekler: (1) görünürlük dengesizliği için duyarlılık kontrolü (aşağıda; yalnızca güveni etkiler, skoru
  değiştirmez, ölçülmeyen deneme uydurulmaz; test vakası Topuria–Volkanovski R1); (2) `JudgingResult`'ta
  4.6'daki `damage_edge`, `grappling_edge`, `top_attacks` ve `outcome.summary_reasons` (ilk hakem
  prompt'unun gereksinimleri); (3) karşılaştırma raporunda Bölüm 3'ün R1 önemli isabet sayıları resmi
  26–15 ile yan yana.

**Fark raporu: eski modül (Aşama 9) → ABC 2025 kuralları**

| # | Eski modül | Yeni motor |
| --- | --- | --- |
| 1 | Katı sıra: etkili vuruş/grappling → (eşitse) "Etkili agresiflik" → (eşitse) "Müsabaka alanı kontrolü". | Son çare kriterleri arasında sıra yok: normalize farkı büyük olan karar verir. Ad "Saldırganlık". |
| 2 | 10-8 "etki" ister; etki = olası knockdown ya da ≥ 5 baş savrulması ve rakibin 3 katı (hacme dayalı). A 3 koşuldan 2'sini, B ve C 3'ünü ister; önemli hasar tek başına hiç yetmez. | 10-8 iki yoldan biri: (a) kazananın önemli hasarı + raunt marjı ≥ 0,25; (b) ciddi baskınlık + bir miktar hasar + kaybedenin ofansı neredeyse yok. Hasar yoksa asla 10-8. |
| 3 | Kriterlerde fark yoksa tamamlanmış raunda 10-10; üç hakem ayrışınca özet de 10-10. | Tamamlanmış raunda 10-10 yok: eşitlik sırayla bozulur ve raunt "çok yakın" olur. 10-10 yalnızca yarım raunda. |
| 4 | Kontrol tek başına puan: 0,06–0,1/sn, 120–150 sn'ye kadar (7–15 etkili vuruş değerinde); takedown 2–3, kontrole dönerse +1–1,5. | Pasif kontrol çok düşük ağırlık (dakikada 0,05); aktif kontrol (vuruş/submission tehdidiyle) ve tek taraflı süre baskınlıkta. Savunma puanlanmaz; rakibin savunma hali yalnızca ofansın sonucu (zorunlu geri çekilme, tek taraflı süre). |
| 5 | Ham olay bayrakları (olası temas, baş savrulması); yalnızca yumruk, diz, tekme. Dirsek, yerde vuruş, submission girişimi, ters çevirme ve hasar sinyalleri girmiyor. | `RoundFeatures` + etkin olay ve sinyal listesi: sonuç, önemli vuruş, hedef bölge, hasar türleri, aktif kontrol, grappling eylemleri. |
| 6 | Güveni < 0,5 knockdown/takedown tamamen dışarıda. | Güven ve sahiplik güveniyle ağırlıklı (olasılıklı). |
| 7 | Güven sezgisel (veri kapsamı × hakem uyumu, ≤ 0,6). | Monte Carlo (300 örnek, sabit seed), P(kırmızı), P(10-8+); düzey en fazla "Orta" ((b)). |
| 8 | < 30 sn kayıt ya da < 15 sn ölçüm: puanlanmaz, toplama girmez. | En olası skor her zaman + `insufficient_data`; yalnızca kayıtta olmayan raunt puanlanamaz ((b)). |
| 9 | Bitiş yalnızca kullanıcı girdisi. | Bitiş önerisi (mevcut sinyallerden), onaysız kazanan yok ((b)). |
| 10 | Teknik karar yok; sonuçsuz yalnızca kullanıcı. | Kasıtsız faulle durdurma: tamamlanan raunt eşiği config'te (3'te 2, 5'te 3) ((b)). |
| 11 | Eksik kayıtta "hesaplanmadı". | "Kayıt tamamlanmadı — R2 sonunda kartlarda önde: X" ((b)). |
| 12 | Ağırlıklar `Profile` dataclass'ına gömülü; gerekçeler motorda Türkçe metin. | Sürümlü JSON (`abc_2025_v1`); gerekçe = kod + sayılar + kanıt olayları, metin `labels.ts` şablonundan ((c)). |
| 13 | Profiller A vuruş, B grappling, C temkinli (10-7 yok). | A kural metni, B hasar odaklı (w1 +%20, w2 −%10), C hacim ve kontrol (w1 −%10, w2 ve w3 +%15); aynı kurallar. |
| Aynı | Üç hakem, karar türleri, köşe eşlemesi, kesinti kuralı (kazanana 9-9, kaybedene 10-8), momentumun puanlamaya girmemesi, "AI tahmini" etiketi, "Kime ait belirsiz" olayların kimseye sayılmaması, güvenin en fazla "Orta" olması. | |

**(a) Raunt puanlama kuralları.** Kod: `judging/weights/` (`abc_2025_v1.json` ve onu doğrulayan
yükleyici), `judging/round_input.py` (raundun girdisi), `judging/rules.py` (tek hakem, tek raunt);
`config.JudgingSettings.weights_file`. Sözleşmede yalnızca yeni enum'lar (`DecidedBy`, `ReasonCode`,
`EdgeStrength`, `DominanceLevel`); henüz hiçbir modelde yoklar, şema ve TS tipleri değişmedi. Test:
`tests/test_judging_rules.py` (22 test, 4.7'nin raunt maddeleri).
- **Ağırlık dosyası:** tüm ağırlıklar ve eşikler (w1–w3, profiller, isabet olasılıkları, baskınlık
  ağırlıkları, 10-8 / 10-7 eşikleri, kenar ve uygunluk eşikleri, görünürlük). Yüklerken doğrulanır:
  bilinmeyen ya da eksik anahtar, her hakem için w1 > w2 > w3, pasif kontrol < aktif kontrol, eksik hasar
  türü, yükselmeyen düzeyler hatadır (sessiz varsayılan yok). Bölüm 6 kalibrasyonu yeni bir dosya
  (ör. `abc_2025_v2.json`) olur.
- **Girdi öğeleri:** raundun sayılan vuruşları, hasar sinyalleri ve grappling eylemleri (takedown, kısa
  takedown, ters çevirme, submission girişimi), her biri üç olasılıkla: oldu (`p_include` = tespit güveni),
  onun (`p_owner` = sahiplik güveni), isabet etti (`p_land`, yalnızca vuruş). Kontrol, tek taraflı süre,
  tempo, etkili süre payı, saldırganlık, alan kontrolü ve görünürlük `RoundFeatures`'tan ölçüm olarak
  gelir. Iska vuruş öğe değildir. Knockdown olay olarak değil, hasar sinyali olarak girer. Kapsam dışı:
  dışlanan bölümler, silinen olaylar, gizli rakip tahmini, klinç, duruş değişimi. "Kime ait belirsiz"
  olaylar ayrı tutulur (puana girmez, yalnızca duyarlılık); "Kimlik çıkarımı" vuruşları hiçbir yere girmez.
- **İsabet olasılığı:** isabet → `outcome_confidence` (yoksa 0,6); blok → (1 − güven) × 0,3; ıska → 0;
  "belirsiz": bölgeye ulaştı 0,35, rakip ölçülemedi 0,2, yakın geçti 0,1; sonucu hiç olmayan eski olay
  0,15. Ağırlık: önemli vuruş 1, klinç/yerde hafif vuruş 0,3; kafa 1, gövde 0,8, bacak 0,6, ölçülemeyen 0,8.
- **Nokta tahmini = Monte Carlo'nun beklentisi:** bir öğenin beklenen payı sahibine
  `p_include × p_land × p_owner`, rakibine `p_include × p_land × (1 − p_owner)` yazılır (Monte Carlo'da
  sahiplik o olasılıkla karşı tarafa geçer). Böylece kartlardaki skor ile (b)'deki olasılık aynı modelden
  gelir. Sonuç: sahiplik güveni 0,95 olan bir vuruşun beklenen %5'i rakibe gider (testte savunmanın
  puanlanmadığı kesin sahipli vuruşlarla denetleniyor).
- **E = w1·D_imm + w2·D_cum + w3·Dom** (A: 1,0 / 0,6 / 0,35). D_imm: anlık hasar sinyalleri, şiddet ×
  beklenen pay. D_cum: 0,25 × √(ağırlıklı beklenen isabet) + çıktı düşüşü + görünür hasar. Dom: dakikada
  aktif kontrol 0,5, pasif kontrol 0,05, tek taraflı süre 0,3; takedown 0,25, kısa takedown 0,08, ters
  çevirme 0,2, submission girişimi 0,15; ezici tempo (rakibin ≥ 2 katı ve dakikada ≥ 4) 0,3; toplam ×
  (0,5 + 0,5 × etkili süre payı).
- **Karar:** |marj| ≥ 0,03 ve |E farkı| ≥ 0,01 ise E; değilse saldırganlık ve alan kontrolü farkından
  büyüğü (≥ 0,05; ikisi de 0–1 ölçeğinde, mutlak fark; tam eşitlikte belirlenimci olsun diye saldırganlık);
  değilse yarım rauntta 10-10, tamamlanmış rauntta eşitlik bozma: E farkı, büyük son çare farkı, önemli
  isabet sayısı ve (plana ek) önemli deneme sayısı; "çok yakın" (`close`). Hiçbiri ayırmıyorsa (pratikte
  yalnızca hiç ölçüm yokken) 10-10 ve `tie_unbroken` gerekçesi: sessizce 10-10 verilmez, durum yazılır.
- **10-8 / 10-7** (yalnızca E karar verdiyse): önemli hasar = güveni ≥ 0,5 (ya da kullanıcı eklemiş)
  knockdown, D_imm ≥ 0,8 ya da D_cum ≥ 1,0. (a) önemli hasar + marj ≥ 0,25; (b) grappling ölçülemedi
  değilse, Dom ≥ 0,8, etkili süre payı ≥ 0,5, D_imm + D_cum ≥ 0,15, kaybedenin temposu ≤ 2/dk ve E'si
  kazananınkinin ≤ %20'si. 10-7: önemli hasar, Dom ≥ 1,2, etkili süre payı ≥ 0,7, kaybedenin E'si ≤ %10.
  Önemli hasar var ama marj kısaysa `ten_eight_margin_short`, hasarsız ciddi baskınlıkta
  `no_ten_eight_without_damage` gerekçesi.
- **Gerekçeler:** 2–4 tane, sırayla kararı veren kriter, fark büyüklüğü, hasar (yoksa isabetler),
  "grappling ölçülemedi", "yetersiz veri", baskınlık; kesinti varsa ikinci sırada. Her biri kod + sayılar +
  kanıt olay kimlikleri (hasar sinyali kendi vuruşunu ya da knockdown'unu gösterir).
- **Raundun bütünü:** hasar ve grappling üstünlüğü (taraf + güç: yok / hafif / belirgin / büyük;
  grappling ölçülemediyse "ölçülemedi"), baskınlık düzeyi (yok / biraz / ciddi = 10-8 düzeyi / ezici =
  10-7 düzeyi), en etkili 3–5 saldırı (E'ye katkıya göre; vuruş ve yarattığı hasar sinyali tek saldırı).
- **Duyarlılık (yalnızca güven; (b) "çok yakın" düzeyine sınırlar):** (1) *görünürlük:* yakalama tahmini
  = (1 − sırtı dönük pay) × bilek ölçülme payı; iki dövüşçü arasında oran ≥ 1,15 ise az görünen dövüşçünün
  hacim terimleri (ağırlıklı beklenen isabet, tempo, saldırganlığın deneme parçaları; en çok 3 kat) bu
  oranla artırılır ve kazanan değişiyor mu bakılır; hasar sinyalleri ve skor değişmez, deneme uydurulmaz;
  (2) *belirsiz sonuç:* sonucu belirsiz vuruşlar çıkarılınca kazanan değişiyor mu; (3) *kime ait belirsiz:*
  bu olaylar tümüyle bir dövüşçüye verilince kazanan değişiyor mu.
- **Örnek kayıtlar (karalama kopyaları; işlev denemesi, doğruluk değildir; `local/bolum4/tools/round_check.py`):**

  | Kayıt | Raunt | A / B / C | Ayrıntı |
  | --- | --- | --- | --- |
  | Volkanovski–Topuria | R1 | 10-9 Volkanovski ×3 | E 0,41 – 0,24, marj 0,26; hasar sinyali yok. Görünürlük oranı 1,33 (Topuria az görünüyor; elle sayımdaki yakalama farkı kabaca 2,5); Topuria'nın hacmi bu oranla artırılınca da raunt dönmüyor, güven sınırlanmaz. **Resmi: üç hakem Volkanovski.** Önemli isabet: Bölüm 3'te 2/45 – 1/21 ("isabet" sonuçlular), motorun ağırlıklı beklenen isabeti 4,7 – 2,3 (oran 2,0); **resmi 26 – 15** (oran 1,7). Sayılar çok düşük (temkinli isabet ayarı), oran yakın. |
  | | R2 (kısmi, nakavt) | 9-10 Topuria ×3 | Topuria'nın olası knockdown'u (güven 0,40): D_imm 0,29, en etkili saldırı; önemli hasar sayılmaz (güven < 0,5), 10-8 değil. Görünürlük oranı 1,98, dönmüyor. Bitiş (b)'de. |
  | Khabib–Poirier | R1 | 9-10 Poirier ×3 | Yetersiz veri (ölçülen %35) ve grappling ölçülemedi (bilinmiyor %63, sarılı tahmini %35); görünürlük ve "kime ait belirsiz" olaylarla dönüyor: (b)'de düşük güven. Resmi raunt kartı yok. |
  | | R2 | 10-9 Khabib ×3 | Yetersiz veri (%21), grappling ölçülemedi (%78 / %25). |
  | | R3 | 10-9 Khabib ×3 | Yetersiz veri (%24), grappling ölçülemedi (%76 / %10). |

- **Süre:** raunt başına girdi + üç hakem + duyarlılık 1,3–2,4 ms (özellikler önbellekte).
- **(b) için notlar:** `RoundInput.partial` hakemlerin "yarım raundu"dur (10-10 mümkün): raunt bir bitişle
  ya da durdurmayla erken bittiyse. `RoundSegment.partial` kayıtta kısa kalan rauntta da doğru
  (Khabib–Poirier R1 ve R2: 291 sn); (b) bunu maç sonucuna göre ayırır (bitişin olduğu son raunt yarım,
  kaydı eksik raunt tamamlanmış ama eksik veri). Monte Carlo aynı öğe olasılıklarını çeker.
- **Bilinen sınırlar:** tüm sayılar başlangıç tasarım değeri; görünürlükten yakalama tahmini elle sayılan
  farkın altında kalıyor (1,33 – 1,98'e karşı kabaca 2,5), Bölüm 6'da etiketli verilerle ayarlanmalı;
  "belirsiz" sonuç olasılıkları doğrulanmadı.

**(b) Üç hakem, belirsizlik ve maç sonucu (4 Aralık 2026, `5f1e713`).** Kullanıcı kararları: nokta tahmininde sahiplik payı rakibe yazılmaya devam eder; tamamlanmış rauntta hiçbir şey ayırmıyorsa 10-10 yok, raunt "Puanlanamadı (veri yok)" (`no_data`); (c)'de şema v2 geçişi onaylı; grappling "bilinmiyor" payı ≥ %50 olan raunt kartlarda "Ölçülemedi", sonucu değiştirebiliyorsa kazanan açıklanmaz ("Kesin tahmin yok"), onaylı bitiş her durumda geçerli; görülmeyen vuruş hacmi için yakalama oranına göre belirsizlik (yalnızca güven). Kod: `judging/engine.py`, `montecarlo.py` (300 örnek, seed 2025; σ = √((1−c)/(n+1)), c = 0,27 × görünürlük yakalama tahmini, medyanı 1), `levels.py` (çok yakın / düşük / orta; "yüksek" kapalı), `finish.py` (bitiş önerisi), `outcome.py` (karar türleri, teknik karar / sonuçsuz, eksik kayıt, "Ölçülemedi" pivot kontrolü, maç olasılıkları, `summary_reasons`). Sözleşme 1.15.0: `JudgingResult`, `FinishMethod.accidental_foul` (seçenek düzenleyicide (c)'ye kadar gizli). Test: `tests/test_judging_engine.py` (21); pytest 386 geçti.
- Örnekler: Topuria–Volkanovski R1 Volkanovski 10-9 ×3, P 0,94 (görülmeyen hacim olmadan 0,98), Orta; R2 Topuria 9-10, P 0,52 çok yakın; öneri **R2 3:32 (saat), KO/TKO, Topuria, 0,8** (resmi R2 3:32 KO). Khabib–Poirier: üç raunt "Ölçülemedi"; öneri **R3 2:06 (video), yöntem/kazanan belirsiz, 0,6** (resmi submission R3 2:06). Motor 61–85 ms.
- Kullanıcı (b)'yi onayladı (5 Aralık 2026). `check.cmd` baştan çalıştırıldı ve temiz: pytest 386, şema ve TS
  tipleri güncel, tsc, oxlint, node --test 102, derleme. (Şema sürümü değişince altın dosyalar da yeniden
  üretilir: `python -m tests.support.frame_fixture` ve `quality_fixture`; ikisi `schema_version` içerir.)

**(c) API, arayüz ve dışa aktarma (5 Aralık 2026).** Plan onaylıydı (başlangıç notu aşağıda); kullanıcı
yanıtları uygulandı. Eski Aşama 9 motoru kalktı, tek puanlama sistemi kaldı.
- **API:** `GET /jobs/{id}/judging` → `JudgingResult`; `/scorecards` yok (404). Motorun girdisi tek yerde:
  `judging/analysis.py` → `judge_analysis` (`case_of`: `Job.rounds` + `features.report`'un raunt kapsamları,
  `Job.bout`, `MatchSetup.ending` / `deductions`, `track_by_round`: raunt başına `TrackQuality`, böylece
  `RoundDataQuality.track` doluyor). API, dışa aktarma ve `python -m fight_analyzer.judging <iş> [--json]` aynı
  yardımcıyı kullanır. Bellekte sonuç önbelleği (32 kayıt): anahtarda iş, olay ve düzeltme anahtarı, fps ve kare
  sayısı, `FEATURES_VERSION`, `ENGINE_VERSION`, rauntlar (tüm alanlarıyla), maç biçimi (adlar hariç), bitiş,
  kesintiler, dışlanan bölümler, izleme anahtarı, ağırlık dosyasının tamamı ve ayarlar. Önbellekten gelen sonuç
  kimlik dizilerini okumaz (`ident` yalnızca hesaplanırken çağrılır). Karalama sunucusunda Topuria–Volkanovski
  ilk istek 140 ms, önbellekten 24 ms (ikisi de `features.prepare` dahil); Khabib–Poirier 183 ms.
- **Dışa aktarma:** `ExportSnapshot`'a istek anındaki `rounds` (`Job.rounds`) ve `bout` eklendi (eski sıradaki
  dışa aktarmalar için `None`: `match`'teki işaretlerden kurulur). JSON'da `scorecards` yerine `judging`; testte
  dışa aktarılan `judging` API'ninkiyle birebir aynı.
- **Şema 2.0.0:** `Scorecards`, `RoundAssessment`, `RoundSummary`, `JudgeScorecard`, `JudgeRoundScore`,
  `JudgeProfile`, `CriterionMargin`, `Criterion`, `ConfidenceLevel`, `FighterRoundEvidence`, `KeyMoment`,
  `EdgeSummary`, `MatchVerdict`, `VerdictStatus` kaldırıldı; `judging/evidence.py`, `judges.py` ve
  `tests/test_judging.py` silindi. `FinishMethod.ko_tko` ("KO/TKO", `FINISHES` içinde; `ko` ve `tko` duruyor).
  Şema dosyası ana sürümle adlanır: `fight-analyzer.v2.schema.json`; v1 dosyası `x-deprecated` /
  `x-superseded-by` ve açıklamasında "ESKİ SÜRÜM" ile işaretlendi, artık üretilmiyor. `contracts.export.schema_path`
  belgenin `schema_version` ana sürümüne göre dosyayı seçer; `--check` yalnızca güncel dosyayı denetler. TS tip
  üreticisi en yüksek numaralı dosyayı okur. Eski analizler açılır: kartlar saklanmıyordu, önbellekler şema
  sürümüne bakmıyor (karalama işleriyle denendi).
- **Arayüz (en az ve doğru olanı; asıl tasarım Bölüm 5):** `JudgingPanel.tsx` yeni sözleşmeye geçti.
  - Karar kartı: sonuç satırı (bitiş, karar türü, teknik karar, sonuçsuz, diskalifiye, "Kayıt tamamlanmadı — R2
    sonunda kartlarda önde: X", "Kesin tahmin yok: R1'de grappling ölçülemedi"), hakem toplamları, güven düzeyi ve
    olasılık, güveni düşürenler, gerekçeler (kanıt anlarına tıklanır).
  - Bitiş önerisi yalnızca `ending.method == unknown` iken: "Bitiş tespit edildi: R2 3:32, KO/TKO", sinyaller ve
    süre kaynağı, yöntem (KO/TKO seçili; öneri submission ise submission) ve kazanan (öneride yoksa "Kazananı seç";
    seçilmeden "Onayla" kapalı). "Onayla" `PUT /match` ile `MatchEnding` yazar (raunt ve süre öneriden).
    "Düzelt" öneriyi "Maç bilgileri" formuna doldurup oraya kaydırır.
  - Raunt tablosu: üç hakemin skoru, raunt sonucu ("Ölçülemedi" + en olası skor; "Puanlanamadı" + neden), güven
    düzeyi ve olasılık; "Ayrıntı": karar veren kriter, hasar ve grappling üstünlüğü, baskınlık düzeyleri, olasılıklar,
    en etkili saldırılar (videoda o ana gider), hakem başına gerekçeler ve kanıtlar, veri kalitesi.
  - Raunt sınırı yoksa üstte uyarı ve "Raunt sınırlarını girin" (Maç ayarlarına kaydırır; hash yönlendirmesi
    olduğu için bağlantı değil düğme).
  - Metinler `labels.ts` → `JUDGING_LABELS` (gerekçe şablonları `ReasonCode` + `params`; `round_reason`'da `of`).
    Görünüm mantığı `model/judging.ts` (metinsiz; `tests/judging.test.ts`). Süreler tam saniyeye aşağı yuvarlanır
    (126,5 sn → 2:06, maç saati gibi).
  - `MatchEditor`: "KO/TKO (ayrılmadı)" ve "Kasıtsız faulle durdurma" açık (raunt zorunlu, kazanan yok); bitişte
    kazanan artık kendiliğinden kırmızıya ayarlanmıyor, "Kazananı seç" seçilmeden kaydedilmez.
  - İki temada denetlendi (karalama sunucusu, Topuria–Volkanovski açık, Khabib–Poirier koyu; yalnızca anlamsal
    tokenlar). Karalama kopyalarında "Onayla" ve raunt kaldırma denendi, sonra eski hâline getirildi (45531e64'ün
    `match` alanı `null` yerine boş varsayılan oldu; anlamı aynı).
- **Testler:** pytest'te `test_judging_engine.py`'ye 4 test (onaylı KO/TKO ve maç sonrası bölüm, raunt sınırı yok,
  sonuç önbelleği, komut satırı tablosu), `test_contracts.py`'ye şema dosyası seçimi; `/judging` ve dışa aktarma
  `test_pose_pipeline.py`'de, `test_corrections.py`'de. node: `tests/judging.test.ts` (4).
- **Bilinen sınırlar:** Onaylanmamış önerinin kazananı KO/TKO önerisinde yalnızca olası knockdown ya da ağır vuruştan
  gelir; Khabib–Poirier'de yöntem ve kazanan belirsiz kalıyor (sonuç grafiği OCR'ı gelecek iş). Raunt kartının
  yerleşimi ve oynatmayla canlı kart Bölüm 5'te. Görünürlük ve "belirsiz" sonuç olasılıkları Bölüm 6'da kalibre
  edilir. Üretim derlemesinin ana parçası 503 kB oldu (eklenen metinlerle ≈ 490 kB'tan): Vite 500 kB uyarısı veriyor,
  derleme geçiyor; Bölüm 5'te sonuç ekranı ayrı parçaya bölünebilir.
- `check.cmd` baştan temiz (5 Aralık 2026): pytest 378, şema ve TS tipleri güncel, tsc, oxlint, node --test 106,
  derleme. Testlerde eski motorun 13 testi kalktı, yerine 5 test geldi. Karalama dışa aktarması (87536f3f) JSON
  denetiminden sonra iptal edildi: MP4 yazımı ≈ 40 dk sürüyor ve `check.cmd` ile aynı anda çalışınca pytest çok
  yavaşlıyor.
- **(c) raporuna kullanıcı yanıtları (5 Aralık 2026):**
  1. Onay formunda öneri submission ise "Submission", diğer durumlarda "KO/TKO" seçili gelir (uygulanan davranış
     onaylandı).
  2. Kazanan her zaman açıkça seçilir; bitiş seçilince kendiliğinden kırmızı olmaz (uygulanan davranış onaylandı).
  3. 500 kB derleme uyarısı Bölüm 5'e kaldı: sonuç ekranı orada yeniden kurulacak ("Bölüm 5 için arayüz notları").
  4. Kullanıcı ekranları test edecek; merge için kendisi haber verecek (o zamana kadar merge / push yok).
  - Ajan kuralı kaldırıldı: kod okuma, araştırma ve bağımsız inceleme için ek ajan açılabilir (CLAUDE.md "Çalışma
    düzeni"). Bu dosyadaki eski "kod okumak için ajan açılmaz" notları o oturumların kaydıdır, artık geçerli değil.

### Bölüm 4c için başlangıç notu (5 Aralık 2026)
Yapıldı (5 Aralık 2026): sonuç yukarıda, "Hakem motoru: ABC 2025" → "(c) API, arayüz ve dışa aktarma". Aşağıdaki
not plan olarak kalıyor.

(c) yeni bir oturumda başlar: API, arayüz ve dışa aktarma entegrasyonu. Dal `v2/bolum-4` (`bf9c723` (a),
`5f1e713` (b), ardından notlar); main'e birleştirilmedi ve push edilmedi, ikisi de yalnızca kullanıcının
sözüyle. (c) aynı dalda sürer. Çalışma düzeni aynı: önce ilgili kodu oku, kısa özet ve plan, onay, sonra kod;
sonunda commit, notlar, kısa rapor ve onay. Kod okumak için ajan açılmaz.

**(c) için verilmiş onaylar:** `/scorecards` → `/judging` ve dışa aktarılan JSON'da `scorecards` → `judging`
(4 Aralık 2026); `Scorecards`'ın kaldırılması ve şema v2 geçişi (5 Aralık 2026); CLAUDE.md'deki "Puanlama yeri"
maddesi ve belgeler `/judging`'e göre güncellenir. Sonuç grafiği OCR'ı bu bölümde yok (gelecek iş).

**Yeni motorun girişi (hazır):** `judging/engine.py` → `judge(Case, weights, settings.features)`;
ağırlıklar `judging.weights.load(settings.judging.weights_file)`. `Case` alanları:
- `inp`: API'deki `_inputs(store, settings, job)` (`features.prepare`, düzeltmeler uygulanmış);
- `rounds`: `job.rounds`'taki her segment, `features.report(...)` raunt kapsamıyla eşleşmiş
  (`RoundSlot(segment, features)`, `scope.round == segment.index`);
- `bout`: `job.bout`; `ending` ve `deductions`: `job.match`'ten (yoksa `MatchEnding()` ve boş);
- `track`: raunt başına izleme kalitesi (`TrackQualityReport` kapsamlarının `fighters` listesi,
  `tracking/quality.summarize`). CLAUDE.md, raunt bazlı kalite özetinin dışa aktarılan JSON'a
  `JudgingResult` ile gelmesini istiyor; alan hazır (`RoundDataQuality.track`), henüz doldurulmuyor.
- Örnek kurulum: `local/bolum4/tools/engine_check.py` → `case_of`. Bir maç iki örnek kayıtta 61–85 ms sürüyor,
  istek anında hesaplanabilir.

**(c) işleri:**
1. `GET /jobs/{id}/judging` → `JudgingResult`, bellekte sonuç önbelleğiyle. Önbellek anahtarı CLAUDE.md'ye
   göre: olay anahtarı, düzeltme anahtarı, `FEATURES_VERSION`, raunt / maç ayarı / bitiş / kesinti / dışlanan
   bölüm özeti, ağırlık sürümü, seed ve `engine.ENGINE_VERSION`. API ile dışa aktarma `Case`'i tek bir
   yardımcıdan kursun (raunt kurulumu ve dışlananlar için yapılan "tek yer" kuralı burada da geçerli).
2. Eski motoru kaldır:
   - kodu: `judging/__init__.py` (`compute`, `_verdict`, eski `decision_type`), `judging/evidence.py`,
     `judging/judges.py` ve testleri;
   - eski sözleşmeleri: `Scorecards`, `RoundAssessment`, `RoundSummary`, `JudgeScorecard`, `JudgeRoundScore`,
     `JudgeProfile`, `CriterionMargin`, `Criterion`, `ConfidenceLevel`, `FighterRoundEvidence`, `KeyMoment`,
     `EdgeSummary`, `MatchVerdict`, `VerdictStatus`. `DecisionType`, `MatchSetup` ve `MatchEnding` kalır.
   - `rounds.judging_setup` kalır: dışa aktarmanın `match` alanı da onu kullanıyor (`pipeline/export.py`).
   - `judging/__init__.py` yeni motoru dışarı açar; `python -m fight_analyzer.judging <job>` komut satırı
     aracı eklenir.
3. Şema 2.0.0 (büyük sürüm):
   - `SCHEMA_VERSION`; şema dosya adı ana sürümden gelir (`fight-analyzer.v2.schema.json`); `TOP_LEVEL_MODELS`'tan
     `Scorecards` çıkar.
   - `AnalysisExport.scorecards` → `judging: JudgingResult | None` (`contracts/sharing.py`, `pipeline/export.py`).
   - Ardından `npm run gen:types` ve iki altın dosya.
   - Eski kartlar saklanmıyor (istek anında hesaplanıyor) ve dışa aktarılan JSON geri okunmuyor; bu yüzden
     eski analizler açılır kalır.
   - `fight-analyzer.v1.schema.json` repoda kalır ve "eski sürüm" olarak işaretlenir; artık yeniden
     üretilmez. Eski dışa aktarılmış dosyalar ona göre doğrulanabilir, yeni dışa aktarmalar v2'yi kullanır
     (kullanıcı yanıtı 2, aşağıda). Doğrulama dosyanın `schema_version` ana sürümüne göre şemayı seçer;
     `export.py --check` yalnızca güncel ana sürümün dosyasını denetler.
4. Arayüz (asıl tasarım Bölüm 5'te; burada en az ve doğru olanı):
   - `api/client.ts`'te `judging`; `JudgingPanel.tsx` ve `TrackingResult.tsx` yeni sözleşmeye geçer.
   - Raunt kartında "Ölçülemedi" (`unmeasured`) ve "Puanlanamadı" (`no_data` / `excluded`); üç hakemin skoru.
   - Raunt sınırı yoksa her raunt "Puanlanamadı" görünür ve "Raunt sınırlarını girin" uyarısı Maç ayarlarına
     bağlantı verir (kullanıcı yanıtı 1).
   - Gerekçeler `labels.ts` şablonlarından gelir: `ReasonCode` + `params`; `round_reason`'ın `of` parametresi
     asıl gerekçe kodudur.
   - Güven düzeyi ve olasılık; "AI tahmini" etiketi.
   - Sonuç satırı:
     - türler: bitiş, karar, teknik karar, sonuçsuz, diskalifiye;
     - eksik kayıt: "Kayıt tamamlanmadı — R2 sonunda kartlarda önde: X";
     - `withheld`: "Kesin tahmin yok: R1'de grappling ölçülemedi".
   - Bitiş önerisi: yalnızca `ending.method == unknown` iken "Bitiş tespit edildi: R2 3:32, KO/TKO. Onayla /
     Düzelt". Onay `MatchEnding` yazar; `PUT /jobs/{id}/match` zaten `_refresh_momentum` çağırıyor.
   - Onay formu (kullanıcı yanıtı 3): yöntemi kullanıcı seçer, varsayılan "KO/TKO". Knockdown KO anlamına
     gelmez (knockdown sonrası yerde vuruşla durdurma çoğu zaman TKO), bu yüzden motor KO'yu önceden seçmez;
     kullanıcı isterse KO ya da TKO'yu seçer. Önerinin kazananı yoksa kazananı da kullanıcı seçer.
   - Bunun sonucu: "KO/TKO" ayrılmadan kaydedilebilmeli. `FinishMethod`'a `ko_tko` ("KO/TKO") eklenir ve
     `FINISHES` içinde olur; `ko` ve `tko` kalır. Bu, (c)'nin şema v2 değişikliğine girer.
   - `MatchEditor.tsx`'te "Kasıtsız faulle durdurma" açılır (raunt ve zaman, kazanan yok; şu an filtreyle
     gizli).
   - İki temada kontrol; yalnızca anlamsal tokenlar; "Raunt" yazımı.
5. Belgeler: CLAUDE.md "Puanlama yeri" (`/judging`, `engine.judge`, sonuç önbelleği), README (API listesi,
   hakem bölümü, sözleşme tablosu), docs/KULLANIM; bu dosyadaki "AI hakemlik (Aşama 9)" bölümü yeni motora
   göre yazılır.
6. Karşılaştırma raporu: 
   - Topuria–Volkanovski: bitiş önerisi R2 3:32 KO/TKO, resmi R2 3:32 KO. R1 resmi 3-0 Volkanovski; önemli
     isabetler yan yana: Bölüm 3'te 2/45 – 1/21, motorun ağırlıklı beklenen isabeti 4,7 – 2,3, resmi 26 – 15.
   - Khabib–Poirier: yöntem, raunt ve zaman, resmi submission R3 2:06 ile.
   - 4. bölümün kabul ölçütü: örnek videoda raunt skorları, gerekçeler ve bitiş önerisi JSON dışa aktarmada
     görünür.
7. `check.cmd`, notlar, kısa rapor, onay.

**Dikkat:**
- `features.report` kapsam önbelleği `events_key` ile anahtarlanır. Testlerde her sentetik analiz kendi
  anahtarını almalı (`tests/test_judging_engine.py` → `KEYS`); yoksa başka bir testin özellikleri döner.
- Eski motorun `_verdict`'i `accidental_foul`'u puan kararı gibi işler: seçenek arayüzde açılmadan eski motor
  kalkmalı. `nonfight.from_rounds` `accidental_foul`'u zaten erken bitiş sayıyor (maç sonrası bölümü).
- Onaylanmamış bitiş önerisi hiçbir şeyi değiştirmez: dışlanan bölümleri, momentumu, kayıtlı maç ayarını.
  Sonuçta yalnızca `user_confirmed: false` ile görünür.
- Motor, raunt sınırı olmayan analizde her raundu `no_data` verir; eski motor tüm videoyu R1 sayıyordu. Yeni
  davranış kalır, arayüz Maç ayarlarına yönlendirir (kullanıcı yanıtı 1).
- `unseen.base_catch` = 0,27 tek bir rauntla (Topuria R1) seçildi; Bölüm 6'da kalibre edilir.

**Kullanıcı yanıtları (5 Aralık 2026):**
1. Raunt sınırı yoksa her raunt "Puanlanamadı" görünür ve "Raunt sınırlarını girin" uyarısı Maç ayarlarına
   bağlantı verir.
2. `fight-analyzer.v1.schema.json` repoda kalır ve "eski sürüm" olarak işaretlenir. Eski dışa aktarılmış dosyalar
   ona göre doğrulanabilir; yeni dışa aktarmalar v2'yi kullanır.
3. "Onayla"da yöntemi kullanıcı seçer, varsayılan "KO/TKO" seçili gelir. Knockdown KO anlamına gelmez:
   knockdown sonrası yerde vuruşla durdurma çoğu zaman TKO'dur. KO ya da TKO'yu kullanıcı isterse kendisi seçer.
   Önerinin kazananı yoksa kazananı da kullanıcı seçer.

**Yerel yardımcılar (git dışı, `FA_DATA_DIR=local/fa-data`):** `local/bolum4/tools/` →
- `engine_check.py <iş> [--json] [--ending=yöntem:köşe:raunt:saniye]`
- `finish_probe.py`
- `unseen_effect.py`
- `round_check.py`
- `job_info.py`
- `timing_a.py`

Karalama işleri `80b67cce` (Topuria–Volkanovski) ve `931d7565` (Khabib–Poirier); kullanıcının gerçek işine
dokunulmaz.

### Sonuç deneyimi (v2 Bölüm 5, 5 Aralık 2026)
Bölüm 5 üç aşamada yapılıyor: (a) yerleşim, skor şeridi ve raunt kartı, (b) karar ekranı, "Sonucu gizle"
ve Hakem kartları sekmesi, (c) kullanıcı kartı, resmi sonuç girişi ve dışa aktarma. Dal `v2/bolum-5`;
aşama başına commit, notlar, kısa rapor ve onay; merge / push yalnızca kullanıcının sözüyle.

**Plana kullanıcı yanıtları (5 Aralık 2026):**
1. "Sonucu gizle" yalnızca sonucu gizler: kartlar, toplamlar, karar satırı ve kartı, bitiş önerisi ve
   girilmiş bitiş, geçmiş listesindeki özet, dışa aktarma önizlemeleri. Zaman çizelgesi, olaylar, momentum ve
   istatistikler bütün kalır (videonun süresi ve raunt ayırıcıları erken bitişi zaten ele verir).
2. Demo'ya elle yazılmış, sabit bir hakem sonucu gelir. **"Demo verisi"** etiketi şeritte, karar kartında
   ve sekmelerde açıkça görünür; gerçek sonuç gibi okunmamalı.
3. Resmi sonuç ayrı bir kayıttır, AI kartlarını değiştirmez; bitiş girilmemişse "Bitişi resmi sonuçtan
   uygula" düğmesi çıkar ((c)).
4. Skor kartı PDF'i Pillow ile raster (A4, 300 dpi); yeni bağımlılık yok ((c)).
5. MP4'teki "Skor şeridi" katmanı varsayılan olarak **kapalı** ((c)).
- Ek istek: bir raundun son karesinde canlı kartın skoru o raundun resmi kartıyla aynı olmalı (testi var).

**(a) Yerleşim, skor şeridi ve canlı raunt kartı.**
- **Canlı tahmin (arka uç):** `GET /jobs/{id}/judging/live?frame=N` → `LiveRound` (şema **2.1.0**;
  `LivePhase`, `LiveThresholds`). `judging/live.py` → `live_round`:
  - oynatma anı bir rauntun içindeyse raunt o karede kesilir ve "yarım" (`partial`) puanlanır: süren
    raunt 10-10 görünebilir, tamamlanmış raunda 10-10 kuralı değişmez;
  - o kareden sonrası okunmaz: `features.prepare` kesilmiş pencereyle çağrılır (çıktı düşüşü yalnızca
    o ana kadarki kısmı karşılaştırır), `features.known_by` yalnızca o kareye kadar **biten** olayları
    ve hasar sinyallerini bırakır (yer kontrolü o ana kadarki kısmıyla sayılır), `features.scope(...,
    known_only=True)` ayrı önbellek anahtarı alır;
  - raundun son karesinde hiçbir şey kesilmez: pencere, özellik kapsamı, durum (`engine.round_status`,
    `judge` ile ortak), kesintiler ve Monte Carlo tohumu `GET /judging`'inkiyle aynıdır, kart birebir
    aynı çıkar. Motorun mantığı değişmedi, `ENGINE_VERSION` aynı (1);
  - raunt arası / öncesi / sonrası ve raunt sınırı yoksa `judged` boş, `phase` ve `round` doludur.
  - Bellekte 64 kayıtlık önbellek (sonuç anahtarı + raunt + kare). Karalama kopyalarında istek başına
    22–33 ms (`prepare` ≈ 10 ms, özellikler ≈ 4 ms, motor ≈ 18 ms); arayüz oynarken saniyede en çok bir
    kez, duraklatınca anında sorar.
  - Denetim: iki karalama kopyasının her raundunda son karedeki canlı kart resmi kartla aynı (Topuria–
    Volkanovski R1 10-9, R2 9-10; Khabib–Poirier R1 9-10, R2 10-9, R3 10-9).
- **Arayüz:**
  - Yerleşim: skor şeridi → karar satırı → video ve yanında 360 px raunt kartı → oynatma çubuğu, zaman
    çizelgesi, raunt çubuğu ve dışlanan bölümler → sekmeler. 1180 px altında raunt kartı denetimlerin
    altına iner. Sonuç ekranı artık diğer ekranlar gibi en fazla 1440 px (`--page-max-wide` kalktı).
  - Skor şeridi (`ScoreStrip.tsx`, mantık `model/strip.ts`): siyah bant; solda kırmızı, sağda mavi köşe
    adı (düzenlenebilir), ortada planlanan her raunt için üç hakemin skoru (A, B, C alt alta) ve raundu
    alanın renginde nokta, rauntların hemen yanında hakem toplamları (aşağıda, onay düzeltmesi 1).
    "Ölçülemedi", "Puanlanamadı", hakemler ayrıştı, onaylı bitişin raundu ve sonrasındaki "yapılmadı"
    rauntları ayrı gösterilir (düzeltme 3). Oynatılan raunt vurgulu; hücreye tıklayınca raundun başına
    gidilir. Altında "AI tahmini" (Demo'da "Demo verisi"), "Tarafları değiştir" ve "Dövüşçüleri yeniden
    seç".
  - Karar satırı (`judgingParts.tsx` → `DecisionLine`): "X kazandı · KO/TKO · R2 3:32",
    "X kazandı · Bölünmüş karar · 10-9, 10-9, 9-10"; onaylanmamış bitiş "Bitiş önerisi: … — onay
    bekliyor" ve "Özette onayla" düğmesi; eksik kayıt ve "Kesin tahmin yok" kendi metniyle.
  - Raunt kartı (`RoundCard.tsx`): raunt ve kalan süre (`model/roundClock.ts`: scorebug okuması en fazla
    1,5 örnek eskiyse ve aynı rauntsa; yoksa `clock_start` ya da raunt süresinden dışlanan bölümler
    düşülerek "≈"), "Şu an önde" ve panelin o köşeye verme olasılığı ile güven düzeyi, hasar / baskınlık /
    süre için iki taraflı çubuklar (`model/liveBars.ts`: değer ÷ 10-8 eşiği; yarım çubuk eşiğin 1,5
    katı, çizgi 2/3'te; önemli hasar — ör. nitelikli knockdown — çizgiye ulaşır). Raunt bitince üç
    hakemin skoru, kararı veren kriter ve güven; "Neden?" gerekçeleri ve kanıt zamanlarını açar.
  - Sekmeler (`ui/Tabs`): **Özet** (`SummaryTab.tsx`: sonuç ve gerekçeleri, bitiş önerisi "Onayla /
    Düzelt", raunt satırları, "Maç ayarları" ve "Maç bilgileri"), **Hakem kartları (AI)**
    (`JudgingPanel.tsx`: raunt tablosu ve ayrıntı; (b)'de yeniden kurulacak), **İstatistikler**
    (`FeaturesPanel`: kapsam Tüm maç · R1… · Oynatma anına kadar; "Dakikada önemli deneme" ve yan
    panellerden gelen "Hareket ve baskı"), **Olaylar ve momentum** (olay listesinde Zaman · Köşe · Olay ·
    **Güven** başlıkları; momentum çubuğu buraya taşındı), **Veri kalitesi** (eski "Kimlik takibi":
    kapsam seçici, iki dövüşçünün kalitesi yan yana, takip şeritleri ve kaydı), **Dışa aktar**.
  - Plandan sapma: "Maç ayarları", "Maç bilgileri" ve bitiş önerisinin onayı (b)'yi beklemeden (a)'da
    "Özet"e taşındı (iki kez taşımamak için). Raunt kartındaki ve Hakem kartları sekmesindeki "Raunt
    sınırlarını gir" Özet'teki Maç ayarlarına götürür.
  - Kalkanlar: `FighterHeader.tsx` (adlar ve eylemler şeride, momentum `MomentumBar.tsx` ile Olaylar
    sekmesine), `StatPanel.tsx` (iki yan panel; metrikler İstatistikler'e, kimlik kalitesi Veri
    kalitesi'ne), "Aktivite /100".
  - Zaman çizelgesi: eksen etiketleri ("%100 kırmızı", "%50", "%100 mavi") eğrinin dışında ayrı bir sağ
    sütunda (`.tl--axes`); hiçbir işaret ya da dışlanan bölüm üstlerine çizilemez. Açıklamada
    "Deneysel — kazanma olasılığı değildir" (`MOMENTUM_NOTE`), aynısı momentum çubuğunda.
  - Klavye: ←/→ 5 sn, Shift ile 1 sn (zaman çizelgesinde de); oynatma çubuğundaki atlama düğmeleri 5 sn.
  - Cümle düzeni: `StatPair` etiketleri artık büyük harf değil; büyük harf izin listesinden `.stat dt`,
    `.stats__corner`, `.statpair__label` çıktı.
  - Metinler `labels.ts`'te: `STRIP_LABELS`, `DECISION_LABELS`, `ROUND_CARD_LABELS`, `SUMMARY_LABELS`,
    `QUALITY_TAB_LABELS`, `PLAYBACK_LABELS`, `MOMENTUM_NOTE`; dokunulan `PlaybackBar` ve `ResultScreen`'in
    satır içi metinleri de taşındı.
  - Derleme: sonuç ekranı `React.lazy` ile ayrı parça. Ana parça 503 kB → **392 kB**, sonuç ekranı
    138 kB; Vite 500 kB uyarısı kalktı.
  - Demo (`demo/judging.ts`): tek planlanan 5 dk raunt; sol dövüşçü baskı ve geç olası knockdown, sağ
    dövüşçü klinç, takedown ve yer kontrolü; A ve B solu, C sağı seçer (bölünmüş karar). Canlı kart
    elle yazılmış eğrilerden. `data_origin: "demo"`; şerit, karar satırı, raunt kartı ve sekmelerde
    "Demo verisi". Demo'da Veri kalitesi ve Dışa aktar sekmeleri yok (veri yok).
- **Testler:** pytest `tests/test_judging_live.py` (9: son karede canlı kart = resmi kart, kesinti ve onaylı
  bitişle de; o kareden sonrası okunmaz, süren hasar sinyali bitince sayılır; süren raunt 10-10
  olabilir, tamamlanan raunt "Puanlanamadı"; raunt öncesi / arası / sonrası; eşikler ağırlık dosyasından;
  önbellek; yuvarlanmış bitiş zamanı; kartların listelemediği raunt; video sonunu aşan raunt),
  `test_pose_pipeline.py`'de `/judging/live` API denetimi. node `tests/result-strip.test.ts`
  (6: şerit hücreleri ve toplamlar, oynatılan raunt, kalan süre, 10-8 çubukları).
- **İki temada denetlendi** (karalama sunucusu): açık tema 1280 px (Topuria–Volkanovski: R1'de "2:41
  kaldı" scorebug ile aynı, R1 ve R2 bitince kartlar), koyu tema 1024 px (yatay taşma yok), Demo açık tema
  1280 px. Bulunan ve düzeltilen: `TrackingLanes` da `.tl` sınıfını kullandığı için eksen sütunu onu bozdu
  (ızgara yalnızca `.tl--axes`'te).
- **Bağımsız inceleme (iki salt okunur ajan; bulgular kaynakta doğrulandı) ve düzeltmeler:**
  - Çıktı düşüşünün bitiş zamanı 0,1 ms'ye yuvarlanıyor; kesilen raunttaki sinyal her üç karenin birinde
    "henüz bitmedi" sayılıp canlı kartta yanıp sönüyordu. Tek kural: `features.ended_by` (0,05 ms tolerans;
    `known_by` ve "Şu ana kadar" kapsamı aynı kuralı kullanır). Test eklendi.
  - Video sonunu aşan elle girilmiş raunt son karede de "sürüyor" sayılıyordu: artık video ile biter ve
    kart `GET /judging`'inkiyle aynıdır (test).
  - Kartların listelemediği raunt (girilen bitişten sonraki ya da planlanandan fazla) canlı tahmin almaz
    (test).
  - Canlı kapsamlar ortak özellik önbelleğine yazılmaz (sürüklemede `/features` ve `/judging` kapsamlarını
    itmesinler); canlı kartın kendi önbelleği var.
  - Son karede eşitlik kartlar ve güven içindir; canlı kartın veri kalitesinde izleme özeti yok (sözleşme
    açıklaması buna göre).
  - Arayüz: canlı istek ya da hakem isteği hata verince eski cevap gösterilmez; duraklatılmışken istek
    oynatma çizgisi 200 ms durunca gider (20 hızlı konum değişimi → 1 istek, ölçüldü); Özet'e her dönüşte
    Maç bilgilerine yeniden kaydırma kalktı; hareket analizi olmayan analizde şerit, kart ve sekmeler
    kalıcı "hesaplanıyor" yerine "Hareket analizi yapılmadı" der; Demo'da "Hakem kartları (Demo)",
    canlı kart ve güven düzeyleri "AI tahmini değildir" der, kural seti / Monte Carlo notu gösterilmez;
    kimlik şeritlerinde ←/→ da 5 sn; iki satır içi metin `labels.ts`'e.
  - Bilerek bırakılanlar: süren raundun ilk kısmı dışlanmışsa (`fight_s` 0) API durumu `excluded` der,
    kart "Raundun bu kısmı dışlandı: henüz dövüş süresi yok" yazar; kesintinin rauntta zamanı yok (raundun
    başından sayılır); takedown'ın "kısa" bilgisi ve güveni olay bittikten sonra birkaç saniyeye bakabilir.
- **Bilinen sınırlar:** canlı tahminde kare başına grappling durumları önbellekteki hâliyle kullanılır
  (yumuşatma birkaç kare ileriyi görebilir). Raunt sonuna yakın, sonradan biten bir hasar sinyali canlı
  kartta ancak raundun son karesinde görünür (ör. Topuria R2'de 177. saniyede kırmızı önde, son karede
  knockdown ile mavi). Canlı kartın veri kalitesi özeti izleme kalitesi taşımaz (Veri kalitesi
  sekmesinde var). 1180 px altında raunt kartı dışlanan bölümler listesinin altına düşer (kullanıcı
  onayladı: zaman çizelgesi videonun hemen altında kalır).

**(a) onayı ve düzeltmeler (kullanıcı, 5 Aralık 2026).** (a) onaylandı; açık sorulara yanıtlar ve
düzeltmeler:
1. **Toplamlar raunt sütunlarının hemen yanında**; mavi ad sağ kenarda, kırmızı adla simetrik. Şerit üç
   sütun (`kırmızı · rauntlar+toplam · mavi`, `minmax(0,1fr) auto minmax(0,1fr)`); rauntlar ve toplam
   `.strip__board` içinde. Toplam kısa kalan maçta altında "R1 sonuna kadar" yazar. 860 px altında adlar
   üstte yan yana, rauntlar ve toplam altlarında. 1280 px'de ölçüldü: iki ad kutusu 332 px, eşit.
2. 1180 px altında yerleşim olduğu gibi kalır (zaman çizelgesi videonun hemen altında, raunt kartı onun
   altında).
3. **Onaylı bitişte bitişin olduğu raunt puanlanmaz.** Kural: kullanıcının girdiği ya da onayladığı
   durdurma — bitiş (KO/TKO, KO, TKO, submission, hakem durdurması), diskalifiye, sonuçsuz (kasıtsız
   faulle erken durdurma dahil) — maçın bittiği rauntu kartların dışında bırakır:
   - Motor (`judging/outcome.py` → `before_stop`): hakem toplamları ve `through_round` yalnızca durduğu
     rauntten önceki puanlanmış rauntlardan; durduğu raunt girilmemişse motorun listelediği son raunt.
     Raunt yine hesaplanır (ayrıntısı ve canlı kartı için; son karedeki eşitlik testi değişmedi).
     **`ENGINE_VERSION` 2.** Teknik kararda yarım raunt yine puanlanır (değişmedi). Onaylanmamış bitiş
     önerisi bu kurala girmez (öneri raundu puanlı, toplamda).
   - Arayüz, tek yer `model/judging.ts` → `stoppage`, hücreler `model/strip.ts` → `stripCells`
     (`stopped`: yöntem ve süre, ör. "KO/TKO 3:32", kazananın noktası; `not_fought` + `confirmed`:
     "yapılmadı", kesik çerçeve, soluk). Onaylanmamış öneride sonraki rauntlar "—" (başlıkta "bitiş
     önerisine göre bu raunda gelinmedi"), Özet'te ve tabloda listelenmez.
   - Aynı kural: şerit, Özet'in raunt listesi (artık şeridin hücrelerinden kurulur; "maç bitti · raunt
     puanlanmaz", sonrakiler soluk "Yapılmadı"), Hakem kartları tablosu (durduğu rauntta hakem sütunları
     "—", sonuç sütununda yöntem ve süre, güven "—"; ayrıntıda hakem kartları ve güven yok, "Aşağıdakiler
     bitişe kadar olanlar"; sonraki rauntlar soluk satır; "Toplam (R1 sonuna kadar)"), raunt kartı (o
     raunt bitince ve maç sonrasında "Maç bitti: KO/TKO 3:32").
   - Kullanıcı yalnızca "onaylı bitiş" dedi; diskalifiye ve sonuçsuz da aynı "Bitiş" alanından girilen
     durdurmalar olduğu için kurala dahil edildi (CLAUDE.md'de bitişler arasında diskalifiye de var).
4. **"Maç bilgileri"ndeki "Rauntlar · Başlangıç/Bitiş = şimdiki kare" satırı kalktı.** Raunt sınırları
   yalnızca Maç ayarları ve zaman çizelgesinden düzenlenir; kayıtlı elle sınırlar olduğu gibi kalır (veri
   ve API değişmedi; karalama kopyasında elle girilmiş R1 duruyor). `MatchEditor` artık kare / fps
   almıyor; kullanılmayan metinler ve `.medit__mark` silindi.
5. Bitiş seçiminde "KO/TKO (ayrılmadı)" → **"KO/TKO"**.
- Testler: pytest `test_judging_engine.py` (onaylı bitişte toplam R1'e kadar; bitiş, diskalifiye,
  sonuçsuz ve erken kasıtsız faulde durduğu raunt toplamda yok; R1'de durdurmada toplam yok; raundu
  girilmemiş durdurma son listelenen rauntta). node `result-strip.test.ts` (7: durduğu raunt hücresi,
  "yapılmadı", raundu girilmemiş durdurma, sonuçsuz; onaylanmamış öneri ve teknik kararda raunt puanlı;
  toplam "R1 sonuna kadar").
- Karalama kopyasında (Topuria–Volkanovski) öneri arayüzden onaylandı: şeritte R2 "KO/TKO 3:32", R3–R5
  "yapılmadı", toplam 10-9 ×3 "R1 sonuna kadar"; Özet, Hakem kartları tablosu ve R2 sonu / maç sonrası
  raunt kartı aynı; R1 sonu kartı ve R2 ortası canlı kart değişmedi. Koyu ve açık temada bakıldı; sonra
  kopyanın bitişi yeniden "girilmedi" yapıldı.

**(b) Karar kartı, "Sonucu gizle" ve Hakem kartları sekmesi (6 Aralık 2026).** Onaylı plandaki (b)
maddeleri ve yukarıdaki notlar. Şema **2.2.0**, motor sürümü **3**.
- **Sonucu gizle** (tek yer `frontend/src/model/reveal.ts`, tarayıcı bağlantısı `hooks/useReveal.ts`):
  - Varsayılan açık; tercih, izlenen en ileri kare ve sonucun anı analiz başına
    `localStorage["fight-analyzer.reveal.<iş>"]` (Demo: `.demo`). Okuma ve yazma try/catch'li.
  - **İzlenen = gösterilen en ileri kare** (oynatma ya da atlama). Atlamak kullanıcının kendi adımı,
    canlı kart da hiçbir zaman ekrandaki karenin ötesini göstermez. Oynatırken durum yalnızca bir eşik
    geçilince değişir (raunt sonları, sonucun anı); ekran kare başına iki kez çizilmez. Depoya en çok
    saniyede bir, değişiklikte ve ekrandan çıkarken yazılır.
  - Bir raundun kartları son karesi gösterilince açılır. Sonucun tamamı, sonucun anı gösterilince
    açılır: onaylı durdurmanın raunt sonu, yoksa videonun son yarım saniyesi (video bildirilen uzunluğundan
    bir kare kısa bitebilir). Sonucun tamamı = toplamlar, karar satırı, Özet'teki sonuç ve bitiş önerisi,
    Maç bilgileri'ndeki girilmiş bitiş, durduğu raunt ve "yapılmadı" rauntlar, Maç ayarları'ndaki
    "kısmi" / "bitişte kalan süre" (Özet'te ve seçim ekranında), geçmiş satırı.
  - Gizliyken şerit, Özet listesi ve Hakem kartları planlanan her rauntu gösterir: motor rauntları
    durdurmaya kadar listelediği için eksik satır bitişi ele verirdi (incelemede bulundu).
  - "Sonucu göster" ve "Sonucu gizle" karar satırında. Yeniden gizlemek izleneni sıfırlar. Oynatma
    anı sonucun anındaysa ya da ötesindeyse video sonucun açıldığı raundun başına döner
    (`rehideAt`, `revealRoundStart`: durdurmada durduğu raunt, kararda son raunt, raunt yoksa videonun
    başı). Sonuç ancak yeniden oynatılarak geçilince açılır (kullanıcı düzeltmesi, 16 Aralık 2026).
    Geri dönüşten sonra sonucun anını ve ötesini gösteren kareler, oynatma o anın gerisine inene
    kadar sayılmaz (`passGuard`). Video geri dönüş tamamlanmadan eski konumdan bir kare daha
    gösterebilir. Gerisine indikten sonra ileri atlamak yine sayılır (cevap 1).
  - Sayfa başlığı en fazla adlar: "Kırmızı – Mavi · Fight Analyzer".
  - Bütün kalanlar (karar 1-A): zaman çizelgesi (dışlanan "Maç sonrası" bölümü ve ipucu dahil), olay
    listesi, momentum, istatistikler, Veri kalitesi.
- **Karar kartı** (`DecisionCard.tsx`, içerik `model/verdict.ts`):
  - Oynatma sonucun anını geçince videonun üstünde, sahne içinde açılır (tam ekranda da görünür).
    Onaylı durdurmada video o anda durur. Bitişle birlikte gelen duraklatma da oynatma sayılır
    (arka planda biten video). Karar satırındaki "Karar kartı" yeniden açar.
  - İçerik: kazananın köşe renginde üst çizgi, "KAZANAN", ad, yöntem ve süre, üç hakemin toplamı
    (sayarak; durdurmada "Hakem kartları (R1 sonuna kadar)"), "Neden kazandı?" (`summary_reasons`'ın ilk
    üçü), güven, "AI tahmini — resmi sonuç değildir" (Demo'da "Demo verisi — gerçek bir sonuç değildir").
  - Beraberlik, sonuçsuz, eksik kayıt, "Kesin tahmin yok" ve onaylanmamış öneri: rozetsiz nötr kart.
    Öneride "Özette onayla" düğmesi var.
  - Düğmeler: "Kartları incele" (sekmeye geçer ve odağı oraya taşır), "Tekrar izle" (durdurmada
    10 sn öncesinden, raundun başından önce değil; yoksa ilk rauntun başından), "Dışa aktar" (Demo'da
    yok).
  - Kapanış: Esc (açık bir diyalog Esc'i almadıysa), "Kapat", kartın dışına tıklama ya da
    "Sonucu gizle".
  - Animasyon 200 ms opaklık ve ölçek; azaltılmış hareket tercihinde yok, skorlar da sayılmaz.
  - Odak karta geçer, kapanınca geri döner. Ad kutusunda yazarken kart kendiliğinden açılırsa odak
    alınmaz. Diyaloğun adı "KAZANAN" + başlık.
  - Renk: iki temada aynı beyaz kart. Yeni sahne tokenları `--stage-card*` yalnızca `:root`'ta; metin
    ve işaret çiftleri `tokens.test.ts`'te.
- **Hakem kartları (AI) sekmesi** (`JudgingPanel.tsx`): üstte raunt tablosu ("Ayrıntı" bölüme götürür),
  altında raunt başına bölüm:
  - faz dağılımı çubuğu (`model/mirror.ts` → `phaseShares`; mesafe, klinç, yer, geçiş, bilinmiyor;
    ton ve desenle ayrılır, sayfada 3:1 tokenlar);
  - ayna istatistikler: önemli isabet ve deneme, kafa / gövde / bacak, knockdown, takedown ve denemesi,
    yer kontrolü, aktif kontrol, submission girişimi. Kaynak `GET /features`'ın raunt kapsamı; sekme
    açılınca bir kez, veri anahtarıyla istenir;
  - kararı veren kriter, hasar ve güreş üstünlüğü, dövüşçü özeti, güven;
  - üç hakem ve katlanır gerekçeleri;
  - önemli anlar: `top_attacks`, küçük kare görüntüsüyle, tıklayınca video 1 sn öncesine gider;
  - veri kalitesi rozeti ve ayrıntısı.
  Durduğu raunt bitişe kadar olanlarla, hakem skoru ve güven olmadan gösterilir. Demo'da elle yazılmış
  dört satır karşılaştırma ve sentetik sahneden çizilen küçük kareler var.
- **Veri kalitesi rozeti** (`judging/data_quality.py`, eşikler ağırlık dosyasının `data_quality`
  bloğu: İyi ≥ %85 ölçülen, Orta ≥ %60, neden ≥ %10):
  - Düşük: iki dövüşçünün birlikte ölçüldüğü süre yok, %60'ın altında, veri yetersiz ya da raunt
    "Ölçülemedi". Orta: %85'in altında ya da grappling'in çoğu bilinmiyor. Puana girmez.
  - Nedenler: ölçülemeyen süre; izleme nedenleri eksik görüntü / kamera / örtüşme / düşük görüntü
    kalitesi (iki dövüşçüden kötü olanı); grappling ölçülemedi. Payı en büyük olan önce. Paylar 3
    basamakla karşılaştırılır, böylece tam %10 da sayılır.
  - Plan "görüntü kalitesi ölçülmüyor" diyordu, ama izleme özetinde `image` nedeni var; o da gösteriliyor.
  - Canlı kartta izleme özeti yok: derece aynı paylardan, nedenlerde izleme nedenleri yok.
- **Yeni uçlar:**
  - `GET /jobs/{id}/judging/outcome` → `JudgingOutcome`: aynı önbellekli sonucun yalnızca `outcome`
    kısmı.
  - `GET /jobs/{id}/frames/{n}.jpg`: 320 px JPEG, `jobs/<iş>/frames/<video anahtarı>-<kare>.jpg`.
    Yeni analiz kopyasında klasör baştan; en fazla 200 dosya, en eskiler silinir. Windows'ta kullanımdaki
    dosya sonra silinir; aynı kareyi iki istek yazarsa var olan kullanılır. Geçmiş küçük resminden
    ayrı tutulur (o kendi eski dosyalarını siler).
- **Geçmiş listesi:**
  - Tamamlanmış analizde satırın altında "AI tahmini: X kazandı · KO/TKO · R2 3:32"; köşe renginde
    nokta yalnızca adı geçen kazananda. Öneri "Bitiş önerisi: R2 3:32 — onay bekliyor" yazar.
  - Gizliyse "Sonuç gizli"; analiz hiç açılmadıysa da gizli.
  - Sonuç oturumda iş başına bir kez istenir (`useOutcome`; iş değişince yeniden). Demo satırı
    "Demo verisi: …".
  - Metinler `outcomeText.ts`'te; geçmiş ekranı sonuç bileşenlerini yüklemesin diye ayrıldı.
- **Raunt kartı:** hakem sonucu gelmeden bitmiş bir raundun kartları gösterilmez ("Hesaplanıyor…");
  durdurma bilgisi o sonuçtan geliyor.
- **Saat:** `VideoClock` videonun bitişinde son kareyi oynatma anı sayar. Arka plandaki sayfa kare
  bildirmediği için bitişi bekleyenler (karar kartı, gizleme) onu yine görür.
- **Testler:**
  - pytest `tests/test_judging_badges.py` (7): derecenin eşikleri, nedenlerin sırası ve %10 sınırı,
    motorun rozeti ve `ENGINE_VERSION` 3, `/judging/outcome` = `/judging`'in sonucu, kare dosyası (bir
    kez yazılır, 320 px, küçük resimle karışmaz, yeni kopyada temizlenir, KEEP sınırı), `/frames` ucu
    (JPEG, 404'ler).
  - node `tests/result-reveal.test.ts` (6): sonucun anı (durdurma, öneri, kuyruk), raunt raunt açılma,
    eşikler, yeniden gizleme, depodan güvenli okuma ve başka ekranın okuması, karar kartının
    rozeti / toplamları / tekrar izleme karesi, ayna satırları ve faz payları.
  - `tokens.test.ts`'e kartın çiftleri eklendi. `semantic-tokens.test.ts`'in sahne seçici regex'i düzeltildi:
    eskiden `.stage__x` gibi öğe seçicilerini hiç yakalamıyordu. Düzeltmeyle bir ihlal çıkmadı.
- **Tarayıcıda denetlendi** (karalama sunucusu, Topuria–Volkanovski kopyası; sonra bitiş yeniden
  "girilmedi"):
  - varsayılan gizli: şerit, toplam, karar satırı, Özet, girilmiş bitiş, "kısmi" gizli; sayfa
    başlığı adlar;
  - R1'in son karesinde R1 açılıp depoya yazıldı;
  - videonun sonu oynatılınca 16201. karede kart ve sonuç açıldı;
  - onaylı KO'da kart 15914'te açıldı ve video durdu; kartta "KAZANAN Ilia Topuria · KO/TKO · R2 3:32 ·
    Hakem kartları (R1 sonuna kadar)";
  - Hakem kartları bölümleri, kareler (ilk üretim kare başına 0,6–1,5 sn, sonra diskten), "Veri
    kalitesi: İyi · ölçülemeyen süre %11";
  - Demo'da kart, Esc, "Kartları incele";
  - koyu ve açık tema (kart iki temada beyaz);
  - geçmiş listesi: varsayılan "Sonuç gizli".
  Not: bu bölmede ekran görüntüsü sayfayı büyütüp kırpıyor; yerleşim JS ölçümüyle doğrulandı. Bölme
  gizliyken video kare bildirmiyor; oynatma denemeleri görünür bölmede yapıldı.
- **Bağımsız inceleme** (iki salt okunur ajan, her bulguya bir kuşkucu): 21 bulgudan 16'sı gerçek
  çıktı ve düzeltildi. Bunlar: gizliyken Hakem kartları'nın eksik rauntları; geçmiş satırında görünmeyen
  "AI tahmini"; arka planda biten videoda açılmayan kart; "Sonucu gizle" sonrası açık kalan kart; seçim
  ekranında gizlenmeyen "kısmi"; kartın ad kutusundan odak alması ve diyalog adı; faz çubuğunun
  1,3:1 "Geçiş" dilimi; Ayrıntı düğmesinin adı ve başlık düzeyi; veri kalitesinde %10 sınırı ve
  ulaşılamayan yedek yol; sahne regex'i; kare önbelleğinde Windows yarışı. Tasarım gereği ya da
  ulaşılamaz bulunanlar: oynatırken ileri atlamanın kartı açması, sonun ötesinde yeniden gizlemenin
  hemen açılması (onaydan sonra düzeltildi: geri dönüş), aynı ekranda iş değişimi, `/judging/outcome`'ın
  maliyeti, şemada varsayılanlı alanların "required" görünmesi.
- **(b) onayı ve yanıtlar (16 Aralık 2026):** (b) onaylandı.
  1. "İzlenen" tanımı kalır: gösterilen en ileri kare; ileri atlamak da sayılır.
  2. "Tekrar izle" başlangıçları uygun: durdurmada 10 sn öncesi, kararda ilk rauntun başı.
  - Düzeltme: sonucun ötesindeyken "Sonucu gizle", izleneni sıfırlayıp videoyu sonucun açıldığı
    raundun başına götürür (yukarıda). Testler `result-reveal.test.ts`'te (8): geri dönüş noktası
    (karar, durdurma, maç sonrası, raunt yok), anın gerisinde geri dönüş olmaması, geri dönüşten
    sonra eski konumdan gelen karenin sonucu açmaması, yeniden oynatılınca açılması, gerisine
    indikten sonra atlamanın sayılması. Demo'da denendi: 05:00'ten R1'in başına (00:00) döndü,
    sonuç gizlendi, kart kapandı. Gerçek videoda aynı kanca ve saat çağrısı var. Oturum penceresi
    açık olmadığından (bölme gizli, video kare bildirmiyor) oynatmayla denenemedi.
- **Bilinen sınırlar:**
  - Kareler ilk istekte 0,6–1,5 sn sürer (cv2 ile anahtar kareden çözme).
  - Geçmiş satırı, sonucun anını sonuç ekranının son hesabından okur. Bitiş ekran dışında
    değişirse (ör. API ile) ekran yeniden açılana kadar eski anı kullanır.
  - Zaman çizelgesindeki "Maç sonrası" dışlaması ve raunt ayırıcıları erken bitişi gösterebilir
    (karar 1-A).
  - Dar sahnede (< 400 px yükseklik) kart içinde kaydırılır.
  - Ana parça 392 → 407 kB (geçmiş listesinin sonuç satırı ve yeni metinler; 500 kB uyarısının altında),
    sonuç ekranı parçası 149 kB.

**(c) için notlar (kullanıcı kartı, resmi sonuç, dışa aktarma).**
- Skor kartı PNG/PDF, raunt CSV'si ve MP4 skor şeridi durdurma kuralını uygulamalı. Arka uçta durduğu
  rauntu bulan tek bir yardımcı yok (yalnızca `outcome.before_stop` toplamlar için). Dışa aktarma için
  orada bir yardımcı yazılıp arayüzün `stoppage` kuralıyla aynı olduğu testle bağlanmalı. JSON'da
  `judging.rounds[]` durduğu raundun tahminini taşımaya devam ediyor; bir alanla işaretlenip
  işaretlenmeyeceğine karar verilecek.
- "Sonucu gizle" dışa aktarma önizlemelerini de kapsar (plan 5.3). (c)'de skor kartı önizlemesi
  `model/reveal.ts` geçidinden geçmeli; Dışa aktar sekmesinde bugün sonuç önizlemesi yok.
- MP4 "Skor şeridi" katmanı varsayılan kapalı (karar 5-B); hücreler videoda raunt bittikçe dolar
  (gizleme kuralıyla aynı mantık: raunt sonu, sonucun anı).
- Kullanıcı kartı ve resmi sonuç kişiye aittir: `FighterId` ile saklanır, `swap_corners`'a eklenir,
  testlenir.
- Resmi sonuç ayrı kayıttır, AI kartlarını değiştirmez; bitiş girilmemişse "Bitişi resmi sonuçtan
  uygula" düğmesi (karar 3-A). Kullanıcı kartı ve resmi sonuç da sonucu gösterir. "Sonucu gizle"
  açıkken AI sonucu nasıl açılıyorsa öyle açılmalı ya da kullanıcının kendi girdisi olduğu için hep
  görünür olmalı: (c) planında sorulacak.
- PDF Pillow ile raster (A4, 300 dpi; karar 4-A), skor kartı her zaman açık temada. Yazı tipi Windows
  yazı tiplerinden (MP4 metni gibi), Inter yalnızca woff2.
- Şema bir küçük sürüm daha artar (2.3.0): `AnalysisExport`'a kullanıcı kartı ve resmi sonuç,
  `ExportOptions.scoreboard`.
- **Onaylı plandaki (c) maddeleri (5 Aralık 2026 planı):**
  1. Kendi kartın: her raunt için 10-10, 10-9, 10-8 ya da 10-7 ve kazanan. Kazanan `FighterId`
     olarak saklanır (taraf değiştirmede kişiyle taşınır, `swap_corners`'a eklenir ve testlenir).
     AI hakemlerin yanında gösterilir; farklı rauntlar vurgulanır.
  2. Resmi sonuç: yöntem, kazanan, raunt, zaman ve isteğe bağlı üç resmi hakem kartı (raunt bazında,
     isimli olabilir). AI ile uyum özeti: kazanan, yöntem, raunt bazında uyum, toplamlar. Taraf
     değiştirmede kişiyle taşınır; Bölüm 6 için JSON'a girer.
  3. Raunt kartından girişler: "Kesinti ekle" (dövüşçü, puan, not; raunt otomatik dolar) ve "Görünür
     hasar ekle" (mevcut düzeltme akışı).
  4. Dışa aktarma:
     - anında indirmeler: skor kartı PNG ve PDF (her zaman açık tema, Pillow, yeni bağımlılık yok),
       raunt istatistikleri CSV, hakem sonucu JSON;
     - MP4'e isteğe bağlı "Skor şeridi" katmanı (`ExportOptions.scoreboard`, varsayılan kapalı);
       hücreler videoda raunt bittikçe dolar;
     - `AnalysisExport`'a kullanıcı kartı ve resmi sonuç; şema 2.3.0.
- (c) yeni bir oturumda başlayacak. Başlangıç: bu bölüm, yukarıdaki "Plana kullanıcı yanıtları"
  (3-A, 4-A, 5-B) ve CLAUDE.md "Puanlama yeri". Çalışma düzeni aynı: önce kod okunur ve plan çıkarılır;
  onaydan sonra kod; aşama sonunda commit, notlar, rapor.

**(c) Kendi kartın, resmi sonuç, kesintiler ve dışa aktarma (16 Aralık 2026).** Onaylı plandaki (c)
maddeleri ve yukarıdaki notlar. Şema **2.3.0**, motor sürümü **4**.
- **Kullanıcı yanıtı (açık soru):** "Sonucu gizle" açıkken kendi kartın her zaman görünür (kullanıcının
  girdisi). AI ile karşılaştırma ve farklı rauntların vurgusu AI kartlarıyla aynı kurala uyar: bir raundun
  vurgusu o raundun kartları açılınca görünür. Resmi sonuç ve AI ile uyum özeti AI sonucu gibi gizlenir,
  sonucun anında (ya da "Sonucu göster" ile) açılır.
- **Sözleşmeler** (`contracts/judging.py`, `sharing.py`, `jobs.py`):
  - `RoundScore` (raunt, kazanan `FighterId | None`, kazananın ve kaybedenin puanı); `UserScorecard`
    (yalnızca 10-10, 10-9, 10-8, 10-7; kesintiler öncesi); `OfficialJudge` (ad, raunt skorları, kartta
    yazdığı gibi: kesintiler dahil, 9-9 olabilir); `OfficialResult` (yöntem, kazanan, karar türü, raunt,
    süre, en çok üç resmi kart; tutarlılık doğrulaması: bitiş kazanan ister, no contest kazanan almaz,
    beraberlik türü kazanansız, kasıtsız faul raunt ister).
  - `Job.user_card`, `Job.official` (parametrelerde); `AnalysisExport.user_card` / `official`;
    `ExportOptions.scoreboard` (varsayılan kapalı, karar 5-B); `JudgingExport` (anında JSON);
    `JudgingResult.stopped_round`.
- **Taraf değiştirme:** `jobs/store.py` → `PERSONAL_INPUTS` = maç bilgileri, `user_card`, `official`;
  `swap_corners` hepsini `swap_fighter_ids` ile takas eder (test: geri takas girdileri birebir geri getirir).
  CLAUDE.md "Köşeler" buna göre güncellendi.
- **API:** `PUT /jobs/{id}/user-card` (boş kart = yok), `PUT` / `DELETE /jobs/{id}/official`. Planlanan
  raunt sayısının ötesine puan 422; Maç ayarlarında raunt sayısı, kendi kartında ya da resmi sonuçta puanı
  olan bir raundu düşüremez (409, kesinti ve bitişteki gibi). Hiçbiri AI kartlarını, momentumu ya da
  dışlanan bölümleri değiştirmez; sonuç önbelleğinin anahtarına girmez.
- **Durdurma kuralı tek yerde, iki tarafta:** `judging/outcome.py` → `stoppage` / `stoppage_of` ile
  tarayıcının `model/judging.ts` → `stoppage`'ı `shared/fixtures/stoppage.json`'daki 9 elle yazılmış durumla
  denetlenir (onaylı KO, raundu girilmemiş bitiş, öneri, diskalifiye, erken kasıtsız faulle sonuçsuz,
  teknik karar, Ölçülemedi / ayrıştı / puanlanamadı, sınırı olmayan raunt). Aynı fikstür şeridin
  hücrelerini (`stripCells` ↔ `export/scoreboard.py` → `cells`) ve sonucun anını (`endFrame` ↔
  `end_frame`) da denetler.
- **JSON'da durdurulan raunt (açık karar):** `JudgedRound`'a alan eklenmedi; sonuca
  `JudgingResult.stopped_round` geldi (motor 4). Raunt tahmini ayrıntı için `rounds`'ta kalır; canlı kart
  değişmedi (son karede eşitlik testi aynı).
- **Kendi kartın** (`model/userCard.ts`, `hooks/useUserCard.ts`, `JudgingPanel.tsx`):
  - "Hakem kartları (AI)" tablosunda AI hakemlerin ve panelin hemen yanında bir sütun: raunt başına seçim
    (—, "X 10-9/10-8/10-7", "10-10 berabere"). Seçim hemen görünür ve sırayla kaydedilir (art arda
    seçimler birbirini ezmez).
  - Kesintiler AI kartlarındaki gibi düşülür (kazanana kesinti 10-9'u 9-9 yapar); düşüldüyse altında
    "9-9 · kesinti düşüldü".
  - AI paneliyle karşılaştırma: "Aynı", "Farklı skor", "Farklı kazanan" (satırın solunda uyarı çizgisi);
    panel ayrıştıysa, Ölçülemedi ya da puanlanmadıysa karşılaştırma yok. Yalnızca raundun kartları
    açıkken.
  - Toplam: AI toplamlarının saydığı rauntlar, `outcome.through_round`'a kadar (onaylı durdurmada önceki
    rauntlar, eksik kayıtta kesintisiz puanlanan rauntlar, bitiş önerisinde öneri raundu dahil); toplam yoksa
    motorun listelediği rauntlar. Gizliyken girilen her raunt (durdurma ele verilmesin). Kural tek:
    `model/userCard.ts` → `countedRounds` ve `export/cards.py` → `counted_rounds` (skor kartı ve CSV'nin
    `counted` sütunu da bunu kullanır). Tablonun altında her zaman bir özet satırı.
  - Durdurulan rauntta (sonuç açıkken) seçim yerine "—"; Demo'da sütun yok (iş kaydı yok).
- **Resmi sonuç** (`OfficialPanel.tsx`, `model/official.ts`; Özet'te Maç bilgilerinin altında):
  - Form: yöntem, kazanan (kararda "Yok (beraberlik)"), karar türü, raunt ve süre, üç hakemin adı ve
    raunt skorları (tek kutu, kırmızı önce: yalnızca 10-10, 10-9, 10-8, 10-7 ve tersleri; geçersizse
    kutunun altında uyarı, kayıt kapanır; sunucu da aynı kuralla denetler, `OfficialJudge`).
  - Görünüm: resmi sonuç satırı, kartlar ve toplamları, **AI ile uyum**: kazanan ve yöntem (aynı / farklı /
    AI kesin sonuç vermedi / "senin girdin (AI tahmini değil)": onaylı bitişte AI'nın bitişi kullanıcının
    girdisidir), raunt raunt aynı kazanan (resmi panel = raundu puanlayan resmi hakemlerin çoğunluğu;
    durdurulan raunt hariç), toplamlar yalnızca iki tarafın da puanladığı rauntlardan (resmi kartlar ve AI
    hakemleri A, B, C).
  - "Bitişi resmi sonuçtan uygula": Maç bilgilerine bitiş girilmemişse resmi bitişi oraya yazar (karar →
    "Puan kararı", kazanansız; bitiş → yöntem, kazanan, raunt, süre; kasıtsız faul → raunt ve süre).
- **Raunt kartından girişler:** "Kesinti ekle" (oynatılan raunt, raunt arasında az önce biten raunt; raunt
  değiştirilebilir; dövüşçü, −1/−2, not) Maç bilgilerine bir kesinti ekler; "Görünür hasar ekle" mevcut
  düzeltme penceresini oynatma anında açar. Raunt dışında kesinti düğmesi kapalı.
- **Anında indirmeler** (API'de istek anında; `Cache-Control: no-store`, `Content-Disposition` ile
  "topuria-volkanovski-skor-karti.png" gibi):
  - Skor kartı PNG / PDF (`export/scorecard.py`, Pillow): A4, 300 dpi (2480×3508), her zaman açık tema
    (renkler `tokens.css` `:root`'undan; test karşılaştırır), Windows yazı tipleri. Dövüşçüler, sonuç
    satırı ve güven, raunt tablosu (üç hakem, raunt sonucu, güven ve veri kalitesi, kendi kartın sütunu),
    durdurulan raunt "KO/TKO 3:32 · maç bitti · raunt puanlanmaz", sonrakiler "yapılmadı", toplam ("R1 sonuna
    kadar"), kesintiler, resmi sonuç ve resmi kartlar, kural seti / ağırlıklar / motor, "AI tahmini —
    resmi sonuç değildir". PDF tek sayfa raster (A4 MediaBox). Karalama kopyasında PNG ≈ 0,3 sn, PDF ≈ 0,5 sn.
  - Raunt istatistikleri CSV (`export/files.py` → `rounds_csv`, sütun anlamları `export/labels.py`): planlanan
    her raunt; AI paneli ve hakemler, `counted` (durdurulan raunt 0), `stoppage`, güven, veri kalitesi ve iki
    dövüşçünün önemli isabet / deneme / bölge / knockdown / takedown / kontrol / submission sayıları. UTF-8 BOM.
  - Hakem sonucu JSON: `JudgingExport` (dövüşçüler, maç biçimi, maç bilgileri, `JudgingResult`, kendi kartın,
    resmi sonuç).
  - Dışa aktar sekmesi: "Hemen indir" düğmeleri ve skor kartı önizlemesi (96 dpi). Önizleme "Sonucu gizle"
    geçidinden geçer; gizliyken düğmeler durur, altında "indirilen dosyalar maçın sonucunu içerir".
- **MP4 "Skor şeridi"** (`export/scoreboard.py`, `render.py` → `_scoreboard`): üst bandın hemen altında
  (yayının kendi scorebug'ı genelde altta, saati görünür kalsın), adlar, "AI tahmini", raunt hücreleri
  (panel skoru ve kazananın noktası; durdurulan raunt yöntem ve süre) ve toplamlar. Hücre raundun son karesi
  oynayınca, toplamlar / durdurulan raunt / "yapılmadı" sonucun anında açılır (gizleme kuralı). Gizli
  hücrelerin genişliği ve toplam etiketi sonuca bağlı değildir (geniş bir hücre ya da "R1 sonuna kadar"
  erken bitişi ele verirdi; testi var). Ad etiketleri şeridin altında kalır. 4:3 ya da dikey videoda şerit
  kareye sığacak kadar küçülür.
- **Testler:** pytest `test_scorecard_export.py` (23: fikstür 9 durum, motorun `stopped_round`'u, şeridin
  açılma anları, yalnızca seçilince çizilmesi, sonucu önceden ele vermemesi ve dar / dikey karelere sığması,
  AI toplamlarının rauntları (eksik kayıt, durdurma) ve CSV'nin `counted` sütunu, kendi kartında kesintiler,
  resmi sonuç satırı, A4 / 300 dpi / açık tema / PDF MediaBox, renklerin `tokens.css` ile aynılığı, dört
  indirme ucu, CSV'de durdurulan raunt), `test_user_card_official.py` (6: doğrulama, API, raunt sınırı,
  taraf değiştirme, `PERSONAL_INPUTS`, dışa aktarma anlık görüntüsü); `test_pose_pipeline.py`'daki MP4
  dışa aktarması artık şeritle. node `tests/result-export.test.ts` (10: fikstür, kendi kartın seçimleri /
  kesintiler / toplamın rauntları / karşılaştırma, maç bilgilerinin maç biçimiyle kurulması ve formun
  başka yerden gelen değişikliği, resmi skor alanları, resmi panel, uyum, uygulanan bitiş, form denetimi).
- **Tarayıcıda denetlendi** (karalama sunucusu, Topuria–Volkanovski; sonra kopyanın maç bilgileri, kendi kartı
  ve resmi sonucu eski hâline getirildi): gizliyken tablo seçimleri görünür, karşılaştırma ve resmi sonuç gizli;
  "Sonucu göster" sonrası R1 "Aynı", R2 "Farklı kazanan" ve toplam; resmi sonuç formu (okunamayan skor
  kayıt düğmesini kapatır), uyum özeti, "Bitişi resmi sonuçtan uygula" → şeritte R2 "KO 3:32", tabloda R2
  "—" ve kendi toplamın R1'e kadar; raunt kartından R1'e kesinti → AI ve kendi kartında 9-9; Dışa aktar
  sekmesinde önizleme, koyu temada beyaz sayfa; 1024 px'te yatay taşma yok. MP4 şeridi gerçek karelerde
  (R1 sonrası ve KO sonrası) çizdirilip bakıldı.
- **Bağımsız inceleme** (iki salt okunur ajan, her birine bir kuşkucu): 11 bulgudan 9'u gerçek çıktı ve
  düzeltildi:
  - Maç bilgisi hiç kaydedilmemiş 5 rauntluk maçta R4/R5'e "Kesinti ekle" 422 alıyordu (istek varsayılan 3
    rauntla kuruluyordu). Maç bilgisi istekleri artık maç biçimiyle kurulur (`model/matchDraft.ts`; Maç
    bilgileri, öneri onayı ve "Bitişi resmi sonuçtan uygula" da).
  - Kendi kartın toplamı, eksik kayıtta ya da bitiş önerisinde AI toplamlarının saymadığı rauntları da
    sayıyordu; skor kartında ve CSV'nin `counted` sütununda da aynısı. Kural `through_round`'a bağlandı.
  - Resmi sonuçta süre Enter ile kaydedilince kayboluyordu (alan yalnızca odaktan çıkınca yazılıyordu):
    artık denetimli alan, okunamayan süre kaydı kapatır.
  - Kayıttan bulunan ve kazanan söylemeyen bitiş önerisinde "AI ile uyum" kazananı "aynı/farklı" diyordu:
    artık "AI kesin bir sonuç vermedi".
  - Önceki başarısız kayıt hatası, sonraki başarılı kayıttan sonra da ekranda kalıyordu.
  - Raunt kartından kesinti ya da "Bitişi uygula", Maç bilgilerindeki kaydedilmemiş değişikliği siliyordu:
    form artık yalnızca dokunulmamış alanları günceller, çakışmada uyarır (`rebase`).
  - 4:3 ve dikey videoda 5 rauntlu şerit kareden taşıyordu: küçülerek sığar.
  - Çürütülenler: taraf değiştirmeden sonra kuyruktaki kendi kart kaydının girdiyi diğer dövüşçüye bağlaması
    (taraf değiştirme ekranı yeniden kurar), raunt CSV'sinde "AI tahmini" yazısı olmaması (CSV, JSON'lar gibi
    veri dosyası; skor kartında var).
- **Bilinen sınırlar:** gizliyken AI'nın listelemediği bir raunda (ör. bitiş önerisinden sonra) girilen puan,
  sonuç açılınca tabloda görünmez ve toplama girmez (gizleyince yeniden düzenlenebilir); önizleme ilk istekte ≈ 1 sn; skor kartı ve şerit Windows yazı tiplerini kullanır;
  kendi kartı Demo'da yok.
- **(c) onayı ve yanıtlar (16 Aralık 2026):** (c) onaylandı.
  1. MP4'te kararla (ya da teknik kararla) biten maçta toplamlar son raundun bitişinde açılır
     (`export/scoreboard.py` → `video_end_frame`; motorun listelediği son raunt). Sonuç ekranındaki gizleme
     kuralı değişmedi (videonun sonu); eksik kayıtta MP4 de videonun sonunu bekler. Testi var.
  2. Resmi skorlar tek kutuda kalır, ama yalnızca hakemin verebileceği skorlar kabul edilir: 10-10, 10-9,
     10-8, 10-7 ve tersleri (9-10, 8-10, 7-10). Geçersiz skorun uyarısı kutunun hemen altında
     (`aria-describedby` ile bağlı). Tarayıcıda `model/official.ts` → `parseScore`, sunucuda `OfficialJudge`
     (kendi kartla aynı doğrulama, `_judge_scores`). Kesinti sonrası 9-9 gibi skorlar artık girilemez.

### Doğrulama ve kalibrasyon (v2 Bölüm 6, 18 Aralık 2026)
Üç aşama: (a) veri seti ve değerlendirme, (b) golden testler ve ağırlık ayarı aracı, (c) README "Nasıl puanlar?",
model kartı ve belgeler. Dal `v2/bolum-6`; aşama başına commit, notlar ve kısa rapor; merge / push kullanıcının
sözüyle. Arayüz değişmez, yeni bağımlılık yok (korelasyonlar standart `statistics`).

**Plana kullanıcı yanıtları (18 Aralık 2026):**
1. İki maçın dosyalarını Claude taslak olarak doldurur, `verified: false` bırakır; kullanıcı UFCStats'te kontrol
   edip `true` yapar.
2. `media` alanı eklenir: raporda ayrı satırda durur, ayara ve README doğruluk tablosuna girmez, kaynağı yazılır.
3. Eşikler onaylı: v2 ağırlığı için en az 6 kararla biten maç ve 20 resmi kartlı tamamlanmış raunt, LOFO'da v1'den
   en az 2 raunt fazla uyum ve 10-8 F1'inde düşüş yok; 10-8 ayarı için en az 3 resmi 10-8 raunt; "Yüksek" düzey için
   ≥ 0,9 kutusunda en az 15 raunt ve en az %85 doğruluk. (b)'de `config.EvalSettings`'e girer.
4. Kalibrasyon dosyaları, raporlar ve golden fixture'lar public repoya girer. Commit'ten önce bu dosyalarda video,
   kare görüntüsü, yerel yol ya da kullanıcı adı olmadığı taranarak doğrulanır.
- Plandaki öbür kararlar: olaylar kullanıcı düzeltmeleri uygulanmış okunur (`features.prepare`, CLAUDE.md); maç
  başına düzeltme sayısı raporda yazar (ayrı "ham" sütun yok, iki işte de düzeltme yok). Ağırlık dosyası v1,
  motor ve analiz şeması değişmez.

**(a) Veri seti ve değerlendirme.**
- **Sözleşme** `contracts/calibration.py`: `CalibrationFight` (bir dosya) ve `EvalReport` (rapor). Analiz şemasına
  girmez (2.3.0 aynı, TS tipi yok); şeması `calibration/schema.json`, `python -m fight_analyzer.contracts.export`
  yazar, `--check` denetler (`.gitattributes` eol=lf). Dosyalarda `"$schema": "../schema.json"`: VS Code yazarken
  denetler. Sayılar UFCStats'teki gibi: "26 of 52", "3:39"; `ctrl` "--" ölçülmemiş demek (0 değil).
  Doğrulamalar: isabet ≤ deneme; kafa + gövde + bacak ve mesafe + klinç + yer = `sig`; `total` ≥ `sig`; kartlar
  yayımlandığı gibi, kesinti geri eklenince 10-10 / 10-9 / 10-8 / 10-7 olmalı; bitişte kazanan, raunt ve süre;
  kararda raunt ve süre yok, tür zorunlu; beraberlik ↔ kazanan yok; durdurulan rauntta ve sonrasında kart ve
  istatistik yok; teknik kararın türü olur, kasıtsız faulle sonuçsuz kalan maçın kazananı olmaz; bitiş süresi
  raunt süresini geçemez (maçın toplam süresi yazılmasın diye); üç tam kart karar türünü ve kazananı vermiyorsa
  "check the order (red first) of the scores".
- **Paket** `fight_analyzer/eval/`: `dataset` (dosyalar, salt okunur kopya, analizi bulma, köşeler, iki
  çalıştırma, iskelet), `metrics` (saf: Wilson, hatalar, Pearson / Spearman, sayılan olaylar, çoğunluk, 10-8,
  güvenilirlik kutuları, Brier), `compare` (raunt ve sonuç, dosyanın köşeleriyle), `report` (özetler ve
  Markdown), komut satırı. Eşikler `config.EvalSettings` (gösterge sınırları, kapsam notu, profil, `base_catch`).
- **Analizi bulma:** dosyada `job` varsa o; yoksa `video.sha256`, o da yoksa dosya adı (büyük / küçük harf
  önemsiz). Birden çok analiz eşleşirse en yenisi ve bir not. **Köşeler** adlarla eşlenir (büyük / küçük harf,
  aksan, İ / ı, fazla boşluk önemsiz; "Khabib" ile "Khabib Nurmagomedov" eşleşir); analizde ters ise her şey
  dosyanın köşelerine çevrilir (kartlar, olasılıklar, sayılar, kazanan, kesintiler).
- **İki çalıştırma** (`dataset.judge_job`, motorun girdisi yine `judging/analysis.py` → `case_of`): 1) dosyadaki
  resmi bitiş ve kesintilerle: raunt kartları (uygulamada girilen bitişten bağımsız); 2) bitiş bilinmiyor:
  motorun kendisi ne buluyor (bitiş önerisi ya da karar). Maç biçimi dosyadan alınır; analizdekinden farklıysa not.
- **Tanımlar:** resmi raunt kazananı kesintiden önceki hakem çoğunluğu; resmi 10-8 hakem çoğunluğunda ≥ 2 puan
  fark (Monte Carlo'daki kural); AI kartları da kesintiden önce. "Ölçülemedi" olmayan karşılaştırma tarayıcının
  "AI ile uyum" kuralıyla aynı rauntları alır (puanlanmış, ölçülmüş, panel ayrışmamış, onaylı durdurmadan önce,
  resmi kartı var): `shared/fixtures/official-agreement.json`, pytest ve `node --test` ikisi de denetler (yöntem
  grupları, resmi raunt kazananı, karşılaştırılan rauntlar). Güvenilirlik kutuları ağırlık dosyasının güven
  eşiklerinden (0,6 / 0,75 / 0,9); "Yüksek" ekranda kapalı olduğu için o kutudaki raunt ekranda "Orta" görünür.
  Wilson %95 aralıkları; 10'dan az örnekten ya da 5'ten az maçtan çıkan her sayı "gösterge". İma edilen
  `base_catch` = beklenen isabet / resmi isabet / görünürlük tahmini, resmi isabeti en az 5 olan dövüşçü-rauntlardan
  (medyan); yalnızca raporlanır.
- **Salt okunur:** `jobs.sqlite3` ve `-wal` geçici bir klasöre bayt bayt kopyalanır, yalnızca kopya açılır;
  önbellekler yalnızca okunur. Test: veri klasöründeki dosyalar bayt bayt aynı kalıyor, `-shm` / `-wal` oluşmuyor.
  Gözlem (18 Aralık): kullanıcının uygulaması (`start.cmd`: API ve işçi) açıkken işçi veritabanına her ≈ 2 sn
  yazıyor; `data/jobs.sqlite3`'ün değişiklik zamanı değerlendirmeden bağımsız ilerliyor.
- **Komutlar** (backend klasöründe): `python -m fight_analyzer.eval [--fight ID] [--no-write]` →
  `calibration/reports/latest.md` ve `latest.json` (bir dosya değerlendirilemezse çıkış kodu 1, rapor listeler);
  `python -m fight_analyzer.eval new --job ID` → iskelet (adlar, video adı ve sha256, maç biçimi, rauntlar,
  uygulamadaki Resmi sonuç; yer tutucular doldurulmadan denetimden geçmez, var olan dosyanın üzerine yazmaz).
  `calibration/template.json` iskeletin kendisi (test). Nasıl maç eklenir: `calibration/README.md`.
- **İki maç** (taslak, `verified: false`):
  - UFC 298 Volkanovski (kırmızı) – Topuria: sonuç ve R1 kartları UFC.com'un kart görüntüsünden (McCarthy,
    Cleary, D'Amato 10-9 Volkanovski; kesinti yok; "Topuria wins by KO at 3:32 Round 2").
  - UFC 242 Khabib (kırmızı) – Poirier: resmi kart bulunamadı (UFC.com'da UFC 242 kart haberi yok); sonuç Sherdog
    (R3 2:06 submission); medya skorları Sherdog'un üç puanlayıcısı (Pettry, Duffy, Knapp: R1 10-8, 10-8, 10-9;
    R2 10-9 ×3 Khabib).
  - Raunt istatistikleri iki maçta da UFCStats'in üçüncü taraf kopyasından (Hugging Face
    JesterLabs/UFC_FIGHT_ROUNDS_DATA; toplamlar ESPN ve Sherdog ile tutuyor, kafa / gövde / bacak ve mesafe / klinç /
    yer toplamları `sig`'e eşit). UFCStats otomatik okumaya kapalıydı; kullanıcı kontrol edecek. Kaynakta ters
    çevirme sütunu yoktu (`rev` boş).
- **İlk rapor** (kullanıcının veri klasörü: 80b67cce, f7bcc043; hepsi gösterge): önemli isabet tespit 8 / resmi
  116 (beklenen pay 25,6); deneme 195 / 264 (Pearson 0,90); kontrol 4 / 535 sn; takedown 0 / 7, submission
  denemesi 0 / 3; knockdown özellik sayımında 1 / 1, motor için önemli hasar 0 / 1 (güven 0,40 < 0,5). Puanlama:
  1 kartlı raunt (UFC 298 R1, uyum 1 / 1, P 0,94). Medya: 1 / 2 (Khabib R1'i AI Poirier'e veriyor, "Ölçülemedi").
  Bitiş: Topuria R2 3:32 KO/TKO ve kazanan aynı; Khabib R3 2:06 doğru, yöntem ve kazanan belirsiz. İma edilen
  `base_catch` 0,38 (n = 7; şu an 0,27). Ağırlık ayarı ve güvenilirlik tablosu için veri yok (bkz. plan).
- **Testler:** `test_calibration_contract.py` (biçimler, doğrulamalar, repodaki dosyalar ve şema güncel),
  `test_eval_metrics.py` (elle hesaplanmış değerler ve ortak fixture), `test_eval_dataset.py` (köşeler, resmi bitiş,
  analiz bulma, dosya sorunları, veri klasörüne dokunulmaması, iskelet ve şablon), `test_eval_compare.py`
  (sentetik analizde iki çalıştırma, ters köşe, maç biçimi notu, belirlenimci rapor); node
  `official-agreement.test.ts`. `test_judging_engine.py`'de `events_data` yardımcısı `a_case`'ten ayrıldı
  (davranış aynı).
- **Bilinen sınırlar:** UFCStats'in "significant strike" tanımı uygulamanın önemli vuruşuyla birebir değil;
  resmi sayılar raundun tamamı, kayıt kısaysa ölçeklenmez (kapsam yazılır); sayılan olaylar raunt ve dövüşçü
  düzeyinde eşleşir (anlık eşleşme yok); uygulama sürekli yazarsa kopya 5 denemede alınamayabilir (hata verir,
  yeniden denenir).
- **Bağımsız inceleme** (iki salt okunur ajan: mantık ve kurallar / gizlilik / sağlamlık; her birinin bulgularını ayrı
  bir doğrulayıcı çürütmeye çalıştı): 17 bulgu, üçü iki ajanda ortak; 13 ayrı sorun gerçek çıktı ve düzeltildi:
  - Bitiş süresi raunt süresinden uzun olabiliyordu (maçın toplam süresi yazılırsa "12:06"): tüm çalıştırma bir
    istisnayla duruyordu ya da sessizce yanlış sonuç veriyordu. Artık dosya reddedilir; bir dosyanın beklenmeyen
    girdisi (doğrulama, okunamayan önbellek) yalnızca o dosyayı rapordaki sorunlara ekler.
  - Bitiş anı hatası farklı rauntlardaki süreleri raunt içi süreyle karşılaştırıyordu: artık maç süresiyle
    (raunt − 1) × raunt süresi + süre; ortalama yanında n.
  - Kartlarla karar uyumu, AI sonuç vermediğinde (eksik kayıt, "Kesin tahmin yok") resmi beraberlikle "aynı"
    sayılıyordu; yöntem uyumu da sonuç vermeyen AI'ya yöntem yazıyordu. Tarayıcının `decided` kuralıyla aynı
    (`compare.gave_result`).
  - Kasıtsız faulde kazanan yazılıp karar türü yazılmazsa teknik karar sonuçsuz gibi işleniyordu: reddedilir.
  - BOM'lu (Windows editörü) dosya "Invalid JSON" sayılıyordu: `utf-8-sig`.
  - Okunamayan bir dosyanın hata mesajı tam yerel yolu (kullanıcı adıyla) rapora, yani public repoya
    taşıyabiliyordu: artık yalnızca dosya adı ve neden. Repodaki kalibrasyon metinlerinde yerel yol olmadığını
    denetleyen test (raporlar, şablon, README, ortak fixture dahil).
  - Uygulama yazarken alınan veritabanı kopyası tutarsız olabilirdi (ana dosya ile günlük ayrı ayrı kopyalanıyordu):
    artık boyut / değişiklik zamanı kopyadan önce ve sonra aynı olana kadar yeniden alınır (en çok 5 deneme), kopya
    `PRAGMA quick_check`'ten geçmezse hata. Testler: açık bir uygulama bağlantısının günlüğündeki iş kopyada görülür
    ve veri klasörü bayt bayt aynı kalır; bozuk kopya hata verir; `evaluate` önbellek ağacını değiştirmez.
  - Az maçtan çıkan bitiş anı ortalaması, Brier skorları ve ima edilen `base_catch` "gösterge" işaretsizdi.
  - Komut, kod sayfası dışındaki harfli bir adı (ř, ł) yazarken Git Bash'te ya da yönlendirmede çöküyordu: çıktı
    UTF-8.
  - README'de teknik kararın nasıl girileceği yoktu ve denetim mesajı yanlış alıntılanmıştı.
  - Çürütülenler: `--fight` ile yazılan raporun yalnızca o maçı içermesi (tasarım: başlıkta maç sayısı yazar;
    denetim için `--no-write`); yöntem uyumundaki bulgunun "kazanansız bitiş önerisi" kısmı (öneri kazanansızken
    yöntemi hep "belirsiz").

- **(a) onayı (19 Aralık 2026):** kullanıcı (a)'yı onayladı; iki dosyayı UFCStats'te sonra kontrol edip
  `verified: true` yapacak. Kullanıcı kararı: kullanıcı yeni maç videolarını işlerken işçi CPU'yu doldurur ve
  veritabanına sık yazar; bu yüzden değerlendirme ve fixture üretimi bu oturumda karalama kopyasında
  (`local/fa-data`) çalıştı. Veritabanı kopyası alınamazsa araç hata vermeden önce birkaç saniye bekleyip
  yeniden dener.

**(b) Golden testler ve ağırlık ayarı (19 Aralık 2026).**
- **Kopya:** `dataset.copy_database` ana dosya ile günlüğü kopyalar. Kopyalarken ikisi de değişmediyse ve kopya
  `PRAGMA quick_check`'ten geçtiyse kopyayı kullanır; değilse `copy_wait_s` (2 sn) bekleyip `copy_attempts`
  (8) kez dener, sonra hata (`config.EvalSettings`).
- **Golden fixture'lar** (`eval fixtures`, `eval/fixtures.py`): `backend/tests/fixtures/calibration/<id>.case.json`
  (`CaseFixture`: motorun okuduğu olaylar ve hasar sinyalleri, rauntların penceresiyle sınırlı; dışlanan
  bölümler; rauntlar ve özellikleri, `cache_hit` / `compute_ms` sıfırlanmış; maç biçimi, adlar olmadan; izleme
  kalitesi; resmi bitiş ve kesintiler; köşelerin ters olup olmadığı) ve `<id>.expected.json` (şimdiki motor ve
  ağırlıklarla `JudgingResult`). Yazılırken denetlenir: yalnızca fixture'dan puanlama analizdekiyle birebir aynı
  olmalı, değilse hata. Tüm küme yazılınca artık kalibrasyon dosyası olmayan fixture'lar silinir. İki maç
  karalama kopyasından (931d7565, 80b67cce): 118 + 147 KB, sonuçlar 26 + 18 KB.
- **Golden testler** (`test_calibration_golden.py`): her kalibrasyon dosyasının fixture'ı olmalı; her fixture
  kaydedildiği ağırlık sürümüyle yeniden puanlanır ve sonuçla karşılaştırılır (sayılar 1e-6, Monte Carlo
  olasılıkları `p_*` ±0,02); motor sürümü eşleşmeli; fixture'larda yerel yol ve medya dosyası yok. Duyarlılık
  denemesi: w2 / w1 0,4, w3 / w1 0,2, kümülatif ölçek 0,15 ile iki maçta 63 ve 84 fark yakalandı.
- **Ağırlık ayarı** (`eval tune`, `eval/tune.py`): analizleri fixture'lardan, resmi bitiş / kesinti / kartları
  kalibrasyon dosyasından (güncel hâliyle) okur; veri klasörü gerekmez. Yalnızca doğrulanmış ve fixture'ı olan
  maçlar.
  - Izgara (`EvalSettings`): w2 / w1 {0,4, 0,5, 0,6, 0,7}, w3 / w1 {0,2, 0,3, 0,35, 0,45}, kümülatif ölçek
    {0,15, 0,25, 0,35}: 48 aday, 6'sını ağırlık dosyasının kuralları reddeder (w2 ≤ w3; B hakeminde
    0,9 × 0,5 = 0,45). En az 3 resmi 10-8 raunt varsa önemli hasar eşikleri × {0,8, 1, 1,25} ve 10-8 marjı
    {0,2, 0,25, 0,3} de aranır. Şimdiki değerler hep ilk aday; her aday `Weights.model_validate` ile kurulur;
    arama 10 Monte Carlo örneğiyle (kartlar örnek sayısına bağlı değil).
  - Hedef: resmi çoğunlukla raunt kazananı uyumu (kesintiden önce), eşitlikte kart düzeyinde uyum, sonra şimdiki
    değerlere yakınlık (log oranlar); şimdiki ağırlıkların 10-8 F1'ini (aynı eğitim maçlarında) düşüren aday
    seçilmez. Her maç bir kez dışarıda bırakılır.
  - Öneri yalnızca onaylı eşikler tutarsa: `calibration/reports/proposed-<sürüm>.json` (sürüm bir artar, not
    nereden geldiğini yazar); varsayılan yapmak ayrı adım, onay ister. "Yüksek" kapısı şimdiki ağırlıklarla, tam
    Monte Carlo ile. Rapor `calibration/reports/tuning.md` ve `.json`; `--include-unverified` deneme (yalnızca
    ekrana, öneri yok). İki maçla bir saniyenin altında.
  - Bugün: doğrulanmış maç 0, öneri yok. Deneme (doğrulanmamışlarla): 1 kartlı raunt, şimdiki ve seçilen 1 / 1,
    kazanç 0.
- **Config'e taşınan:** `corrections.py`'deki görünür hasar (0,5) ve elle eklenen knockdown (0,8) şiddetleri
  `config.CorrectionSettings`'te (değerler aynı).
- **Belgeler:** CLAUDE.md'ye kalibrasyon satırı (golden test kuralı dahil); `calibration/README.md`'ye golden
  testler ve ağırlık ayarı.
- **Testler:** `test_calibration_golden.py` (fixture kümesi, yeniden puanlama, yalnızca sayılar, fark toleransı,
  fixture'ın kendine yetmesi ve eksik fixture'ın reddi, eski fixture'lar), `test_eval_tune.py` (puan ve F1,
  ızgara ve reddedilenler, elle kurulan tablolarla LOFO seçimi, 10-8 tabanı ve eşitlik, sentetik maçta öneri yok
  ve deneme, önerinin kuralları ve notu), `test_eval_dataset.py` (bekleyip yeniden deneyen kopya, kopyalanırken
  değişen dosya).
- **Bilinen sınırlar:** golden testler motoru korur, özellik çıkarımını korumaz (fixture'daki raunt
  özellikleri donmuş girdidir; özellik değişikliği `eval` raporunda görülür); ızgara küçük ve kaba, az veriyle
  aşırı uyum riski bu yüzden sınırlı tutuldu; rauntlar maç içinde bağımsız olmadığı için dışarıda bırakma maç
  bazında.
- **Bağımsız inceleme** (iki salt okunur ajan: ağırlık ayarı; fixture'lar, kopya ve kurallar; bulgular ayrı bir
  doğrulayıcıdan geçti): 14 bulgu, ikisi ortak; 9 ayrı sorun gerçek çıktı ve düzeltildi:
  - Fixture yazıldıktan sonra kalibrasyon dosyasında köşeler ya da maç biçimi düzeltilirse ayar eski köşe
    bilgisiyle sessizce ters puanlıyordu. Fixture artık analizin köşe adlarını taşır; ayar köşeleri dosyanın güncel
    adlarıyla yeniden eşler, maç biçimini dosyadan alır. Özellik sürümü eski, başka bir analizden ya da okunamayan
    fixture atlanır ve nedeni raporda yazar. Golden test de özellik sürümünü denetler.
  - Hiç 10-8 yokken (F1 tanımsız) "10-8 F1'i düşmesin" koşulu boşa düşüyordu: resmi kartlarda olmayan bir 10-8
    getiren aday artık seçilmez; öneri koşulu da aynı (`tune.ten_eight_worse`). Koşullar `tune.blocked_by`'da,
    sınırları testli; öneri yolu uçtan uca (sahte puanlarla) testli.
  - Yanlış yazılmış `--dir` repodaki bütün golden fixture'ları silebiliyordu: olmayan kalibrasyon klasörü hata
    verir; fixture klasörü kalibrasyon klasörüne bağlı (repodaki `calibration/` → `backend/tests/fixtures/calibration`,
    başka bir klasör → `<klasör>/fixtures`); eski fixture yalnızca en az bir maç okunduysa silinir.
  - Kullanıcının düzeltme ve bölüm notları (serbest metin) public fixture'lara geçebilirdi: fixture'da notlar silinir,
    test denetler.
  - Beklenen sonuçta belgenin şema sürümü de karşılaştırılıyordu (her şema artışı bütün golden testleri
    kırardı): artık karşılaştırılmaz. `eval fixtures --rejudge` beklenen sonuçları repodaki fixture'lardan, veri
    klasörü olmadan yeniden yazar.
  - CLAUDE.md ve test ipucu "varsayılan ağırlık dosyası değişince ENGINE_VERSION" diyordu: düzeltildi (motor
    değişikliği → ENGINE_VERSION + `--rejudge`; ağırlık değerleri → yeni ağırlık dosyası sürümü).
  - Fixture öz denetimi artık JSON'undan okunan fixture'la ve birebir eşitlikle.
  - Çürütülenler / kullanıcıya soru: 10-8 aramasının kat başına değil tüm maçlara göre açılması (10-8 değerleri
    raunt kazananını değiştirmiyor, öneri tüm maçlarda seçiliyor); "kararla biten maç" sayısının kartı
    yayımlanmamış kararları da sayması (onaylı tanım; kart verisini ayrıca 20 raunt eşiği koruyor); "Yüksek"
    kapısının sınırlanmış ("Ölçülemedi" gibi) rauntları da sayması (onaylı tanım: ≥ 0,9 kutusu); fixture yazarken
    önbellek okuma hatası (okuyucular hatayı kendileri yakalıyor).
- **(b) onayı ve yanıtlar (20 Aralık 2026):** (b) onaylandı. İncelemeden gelen iki soruya kullanıcı yanıtı:
  1. "En az 6 kararla biten maç" eşiği yalnızca resmi kartları yayımlanmış kararları sayar
     (`tune.decision_with_cards`).
  2. "Yüksek" kapısı yalnızca düzeyi başka bir nedenle sınırlanmayan rauntları sayar: `max_level` dışında sınır
     ("Ölçülemedi", çok yakın, görünürlük...) varsa raunt ekranda "Yüksek" gösteremez (`tune.uncapped`).
  İkisi de testli; README ve rapor metinleri buna göre.

**(c) README, model kartı ve belgeler (20 Aralık 2026).**
- README'ye iki yeni bölüm:
  - "Nasıl puanlar? (AI hakem, ABC 2025)": kural kaynağı, puanlanan ve puanlanmayanlar, etkinlik formülü ve
    bileşenleri (sayılar `abc_2025_v1.json`'dan), kazanan adımları, 10-9 / 10-8 / 10-7 ve kesinti, üç hakem
    profili tablosu, Monte Carlo güveni ve düzeyler ("Yüksek"in açılma koşulu dahil), ölçülemeyen durumlar,
    maç sonucu.
  - "Model kartı ve doğruluk (v2 Bölüm 6)": kullanım amacı, girdi, sürümler, değerlendirme verisi ve
    eksikleri, nasıl ölçüldüğü, ağırlık ayarı, golden testler, doğruluk tablosu, bilinen sınırlamalar.
- **Doğruluk tablosu:** README'de iki işaret arasında (`<!-- eval:başla … -->` / `<!-- eval:bitti -->`), yalnızca
  doğrulanmış maçlardan (`report.readme_block`).
  - `eval` raporu yazarken tabloyu da yazar (yalnızca repodaki `calibration/` için).
  - `eval readme` tabloyu veri klasörü olmadan `latest.json`'dan yeniden yazar; README'nin satır sonları korunur.
  - Bir test README'deki tablonun `latest.json`'unkiyle aynı olduğunu denetler. Doğrulanmamış veri ve medya
    skorları tabloya girmez.
  - Bugün tabloda "Doğrulanmış maç olmadığı için doğruluk henüz ölçülmedi" yazıyor.
- **Eskiyen yerler güncellendi:**
  - İngilizce özetin durum paragrafı ve test sayıları.
  - "Mevcut durum" notu.
  - AI hakemlik bölümündeki "Bölüm 6'ya kadar en fazla Orta" cümlesi.
  - Aşama 8'in "Değerlendirme seti: yok" maddesi (artık kare düzeyi aracı olduğunu ve maç düzeyindeki
    değerlendirmeyi işaret eder).
  - Klasör listesi (`calibration/`, ortak fixture'lar) ve Kontroller (golden testler).
  - `docs/KULLANIM.md`: yeni bölüm 7a "Resmi sonuçlarla değerlendirme (kalibrasyon)" ve "en fazla Orta"
    cümlesi.
  - Bu dosyada "Doğrulama durumu" ve "Kalan işler".
- **Bağımsız doğruluk denetimi** (iki ajan yeni metinlerdeki her sayıyı ve kuralı koda ve ağırlık dosyasına karşı
  denetledi, bulguları ayrı doğrulayıcılar çürütmeye çalıştı): 18 bulgudan 15'i gerçek çıktı ve düzeltildi.
  - E'nin karar vermesi 0,03 marjın yanında 0,01 E farkı da ister.
  - 10-8'in (b) yolu önemli hasar değil, bir miktar hasar ister.
  - "Grappling ölçülebilmiş" %30 bilinmeyen / %15 gizli eşiğidir ("Ölçülemedi" %50).
  - Düzeyi sınırlayanların tam listesi yazıldı; sahiplik güveninin kalanı rakibe sayılır.
  - "Yüksek"in koşulu %90 olasılığı da içerir ve kendiliğinden açılmaz.
  - Motor bitişi öneri olarak tahmin eder.
  - Ağırlık ayarı 10-8 eşiklerini de arayabilir.
  - Eksik maç türü "beş rauntluk" değil, "4. ve 5. raundu oynanmış" (iki maç da 5 rauntluk).
  - Kılavuzda etkinlik ve tarih alanları eklendi; ön bakış sayıları düzeltildi (deneme toplamı ≈ %74, bir
    yakalama oranı değil; yer kontrolü 0 sn).
  - Çürütülen iki bulgunun önerdiği daha kesin ifadeler de uygulandı: hiçbir ölçüm ayırmazsa raunt
    "Puanlanamadı"; Khabib–Poirier kartları "bulunamadı".
- **(c) onayı ve yanıtlar (22 Aralık 2026):** Bölüm 6 (a, b, c) onaylandı.
  1. Değerlendirme raporu (`calibration/reports/latest.*`) ve README tablosu şimdi yeniden üretilmedi. Kullanıcı
     iki dosyayı `verified: true` yapınca haber verecek, o zaman kendi veri klasörüyle çalıştırılacak.
  2. README'nin İngilizce bölümüne "How it scores" özeti eklendi; doğruluğun henüz ölçülmediğini ve sonucun
     resmi olmadığını yazar.
- **Doğrulanmış iki maçla ilk ölçüm (25 Aralık 2026):** kullanıcı iki dosyayı UFCStats sayfalarıyla karşılaştırdı ve
  `verified: true` yaptı. Değişenler: UFC 242 R2 kontrol süresi 3:42 → 3:41, iki dosyaya `rev` değerleri (hepsi 0),
  kaynak notları.
  - `python -m fight_analyzer.eval` kullanıcının veri klasörüyle çalıştı (80b67cce, f7bcc043); rapor ve README
    tablosu yenilendi. İlk rapora göre yalnızca resmi kontrol toplamı (535 → 534 sn; ortalama mutlak hata 53,5 →
    53,4 sn) ve doğrulama işaretleri değişti; kartlar, olasılıklar ve tespit sayıları aynı.
  - Bütün sayılar "gösterge": 2 maç, 1 resmi kartlı raunt. İki kayıt geliştirmede de kullanıldı (tespit kuralları ve
    eşikleri bunlarda denenip ayarlandı), yani bağımsız bir doğruluk ölçümü değil; README'nin model kartına yazıldı.
  - Golden fixture'lar etkilenmedi: raunt istatistiklerini, `rev`'i ve `verified`'ı taşımazlar. Karalama kopyasından
    yeniden üretilenler repodakilerle bayt bayt aynı.
  - Ağırlık ayarı raporu (`reports/tuning.*`) kullanıcının onayıyla ayrıca yenilendi (`eval tune`): arama iki maçla
    yapıldı, öneri yok (resmi kartlı karar 0 / 6, kartlı raunt 1 / 20; en iyi değerler şimdikilerle aynı), "Yüksek"
    kapalı (1 / 15 raunt).

### Sonraki oturumlar için başlangıç notu (27 Kasım 2026)
(b) onaylandı; 3b kararları uygulandı (yukarıda) ve onaylandı (27 Kasım 2026); gizli rakip tahmini
sayımlara, kontrol süresine ve momentuma girmez, Bölüm 4'te yalnızca "grappling ölçülemedi"
bayrağı ve güven için kullanılır; büyük poz modeli entegre edilmedi, GPU ile ya da ileride yeniden
değerlendirilebilir (kullanıcı kararları, 4 Aralık 2026). Bölüm 3 (a, b ve 3b kararları) main'e birleştirildi;
repo aynı gün kullanıcının isteğiyle public yapıldı (AGPL-3.0, README başında İngilizce tanıtım,
Demo ekran görüntüleri `docs/images/`). (c) ayrıca başlar
(Bölüm 3.5–3.6: `RoundFeatures`, düzeltme katmanı, `python -m fight_analyzer.features` raunt
tablosu). Hazır olanlar: `dominance.measure` (3.4, herhangi bir aralık), olay önbelleğindeki kare
dizileri (`grappling`, `clinch_by`, `grappling_hidden` ve güveni / görülen dövüşçü),
`grappling.phase_seconds` (bilinmeyen ve "sarılı" tahmin edilen süre dahil; (c)'de raunt aralığıyla
çağrılacak), `grappling.active_control` (düzeltilmiş olay listesiyle yeniden hesaplanabilir), 10 Hz
`facing_away` / `wrists_measured`. Khabib–Poirier karalama işi `931d7565` (`local/fa-data`; adlar,
5 rauntluk unvan maçı ve elle düzeltilmiş R3 başı girili); karalama sunucusu kapalı, gerekince
"fa-scratch" yapılandırmasıyla açılır. Karelerle denetim yardımcıları `local/bolum3b/tools/`
altında (`run3b.py`, `grids3b.py`, `coverage.py`, `dets_at.py`, `nms_probe.py`, `gaps.py`, `pick.py`,
`frames_at.py`, `compare_sample.py`, `timing.py`; 3b kararları için `run_hidden.py`,
`hidden_probe.py`, `hidden_episodes.py`, `hidden_trace.py`, `hidden_blind.py`, `stretch_grid.py`,
`clock_probe.py`, `big_pose_test.py`, `fetch_big.py`).

- (a), (b) ve 3b kararları `v2/bolum-3` dalında yapıldı ve kullanıcının sözüyle main'e birleştirilip
  gönderildi (27 Kasım 2026). Repo public: geçmiş dahil herkes görebilir; `local/`, `data/`, videolar ve
  model ağırlıkları git dışında kalmalı.

### AI hakemlik (ABC 2025 hakem motoru, v2 Bölüm 4)
Aşama 9'un motoru (katı kriter sırası, "üç kriterden ikisi" 10-8, tamamlanmış raunda 10-10, kanıt
listeleriyle Türkçe gerekçeler) Bölüm 4c'de kaldırıldı; tek puanlama sistemi ABC 2025 motoru. Kurallar, farklar
ve kararlar "Hakem motoru: ABC 2025 (v2 Bölüm 4)" başlığında. Kısaca:
- `GET /jobs/{id}/judging` → `JudgingResult`; motorun girdisi tek yerde (`judging/analysis.py`), sonuç bellekte
  önbellekli. Dışa aktarılan JSON'da `judging`; komut satırı `python -m fight_analyzer.judging <iş>`.
- Etkinlik `E = w1·D_imm + w2·D_cum + w3·Dom`, son çare kriterleri sırasız, tamamlanmış raunda 10-10 yok, 10-8
  önemli hasar ister; üç hakem (A kural metni, B hasar odaklı, C hacim ve kontrol); ağırlıklar
  `judging/weights/abc_2025_v1.json`.
- Monte Carlo güveni (300 örnek, seed 2025); düzey en fazla "Orta" (Bölüm 6'ya kadar).
- Bitiş, kesinti ve sonuçsuz / diskalifiye kullanıcı girdisi; kayıttaki bitiş yalnızca öneri ("Onayla / Düzelt"),
  onaylanana kadar hiçbir şeyi değiştirmez; onay varsayılan "KO/TKO".
- "Ölçülemedi" (grappling çoğunlukla görülmedi) ve "Puanlanamadı" (kayıtta yok, dışlandı, veri yok); raunt sınırı
  yoksa her raunt "Puanlanamadı".

### Arayüz ve tasarım sistemi (v2 Bölüm 1)
Bölüm 1'de plana göre verilen kararlar (8 Kasım 2026):
- **Tokenlar:** Renk, yazı, boşluk, yarıçap, gölge ve hareket değerlerinin tek
  kaynağı `frontend/src/styles/tokens.css`; bileşenlerde renk kodu yok (bir test
  denetler). Koyu tema ileride aynı adları `:root[data-theme="dark"]` altında
  yeniden tanımlayarak eklenebilir. Hatalar için tabloda olmayan `--danger`
  eklendi (köşe kırmızısıyla karışmasın diye her zaman ikon ve metinle).
- **Kenarlık kontrastı:** `--border-strong` plandaki `#D4D4CE` yerine `#8f8f8a`.
  Giriş alanlarında ve sürükle-bırak çerçevesinde kullanıldığı için beyaz üstünde
  3:1'i geçmesi gerekiyordu (3,25:1; testle doğrulanır). Kart kenarlıkları ve
  ayırıcılar açık kalan `--border` ile çizilir.
- **Video katmanı (overlay) renkleri:** kırmızı `#ff2e4d` aynı kaldı; mavi
  `#19d6f0` (camgöbeği) yerine `#3d8bff` oldu, çünkü camgöbeği arayüzün
  `#2457c5` mavisiyle aynı aileden değildi; koyu sahnede 5,9:1 kontrast veriyor
  ve kırmızıyla benzer parlaklıkta. Diğer kişiler mavimsi gri yerine nötr gri
  (`#a8a8a2`). Tek kaynak `shared/overlay-style.json`; tarayıcı canvas'ı, MP4
  dışa aktarma ve `Fighter.color` (`store.py` → `CORNER_COLORS`) aynı dosyayı
  okur. `npm run gen:types` ayrıca DOM öğeleri için `overlay-tokens.css` üretir.
  Dışa aktarılmış eski MP4'ler eski renkte kalır.
- **Önizleme uç noktası:** geçmiş listesindeki 16:9 önizleme için
  `GET /jobs/{id}/thumbnail.jpg`. Analiz kopyasından 320 px JPEG üretir (seçim
  karesi, yoksa videonun %10'u) ve iş klasöründe `thumb-<anahtar>-<kare>.jpg`
  olarak önbelleğe alır; seçim ya da analiz kopyası değişince eski dosya
  silinir. Şema sürümü değişmedi. Analiz kopyası yoksa 404
  (`thumbnail_unavailable`); arayüz boş koyu kutu gösterir. Demo satırı
  önizlemeyi sentetik sahneden çizer.
- **Sayfa genişliği:** en fazla 1440 px (`--page-max`); **sonuç ekranı** Bölüm 5'e
  kadar eski 1640 px sınırını korur (`--page-max-wide`, `.shell__main--wide`).
  Sonuç ekranının genişliğine Bölüm 5'te karar verilecek. (Bölüm 5a: o da 1440 px; `--page-max-wide` kalktı.)
- Fontlar yerel paket (Inter, Inter Tight); internetten font yüklenmez.
- Sonuç ekranına bu bölümde yalnızca renk ve yazı uygulandı; bileşen metinleri
  Bölüm 5'te `labels.ts`'e taşınacak. `StatPair` ve `Tabs` hazır ama o zamana
  kadar kullanılmıyor.

### Siyah-beyaz-kırmızı kimlik (v2 Bölüm 1 renk)
Bölüm 1'in aydınlık tasarımı üzerine verilen kararlar (12 Kasım 2026); yukarıdaki
Bölüm 1 kararlarıyla çeliştiği yerde bunlar geçerlidir:
- **Tek kırmızı:** `--red` `#c62b3b` yerine `#d0142c`; marka ve kırmızı köşe aynı
  ton. Siyah `--ink` `#0e0e10` (`--text-1` ile aynı), zemin `--bg` `#f2f2f0`.
  `--danger` (`#b42318`) ayrı kaldı ama kırmızıdan renkle ayırt edilemez (1,2:1);
  bu yüzden her zaman ikon ve metinle gösterilir.
- **`--accent`:** ilerleme çubukları, bölüm çizgileri ve aktif işlem adımı bu
  tokenı kullanır. Varsayılanı kırmızıdır; `AppShell` `<main>`'e `data-screen`
  yazar ve Seçim ile Sonuç ekranlarında `--accent` siyaha döner, çünkü orada
  kırmızı yalnızca kırmızı köşeyi anlatır. Üst bar ortak çerçeve olduğu için her
  ekranda kırmızı logo ve kırmızı aktif adım taşır.
- **Siyah üstünde kırmızı:** 3,5:1; yalnızca dolgu, çizgi ve ikon. Bir test,
  oran 4,5:1'i geçerse kuralın güncellenmesi için uyarır. İkinci bir açık kırmızı
  ya da mavi eklenmedi (koyu temayla değişti; aşağıdaki "Tema" bölümü).
- **Sonuç üst kartındaki momentum (geçici):** koyu (`--ink-2`) kutuda, küçük beyaz
  yüzdelerle; büyük ve beyaz bir kutu sayfanın odağı oluyor ve kazanma olasılığı
  gibi okunuyordu. Dikkat dövüşçü adlarında kalsın diye orta sütun daraltıldı.
  Payı metin olarak yüzdeler verir; çubuktaki kırmızı ve mavi yalnızca görseldir.
  Mavi `--ink-2` üstünde 2,6:1 kalıyordu; tema çalışmasında `--blue-on-ink` ile
  iki temada da 3:1'in üstüne çıktı. Momentum hesabı değişmedi; bu alanı Bölüm 5
  yeniden kurar.
- **Kenarlık:** `--border-strong` `#8f8f8a` yeni zeminde 2,9:1'e düştüğü için
  `#858580` (3,3:1). `--border` `#deded9`; kartlara `--shadow-card` eklendi.
- **Üst bar adımları:** onay işareti, açık ekrandan önceki adımlar demektir
  (ekran okuyucu "önceki adım" der); kabuk işin gerçek durumunu sorgulamaz.
- **Geçmiş satırı:** satır artık `<button>` değil; tek bağlantı "Aç"tır ve
  tıklama alanı satırın tamamını kaplar. Olay sayısı olay aşaması çalışana kadar
  boştur.
- **Tanımlar ("?"):** her biri hesaplamadan çıkarıldı ve `labels.ts`'te durur.
  "Diğer" olay türü üretilmediği için tanımı yok. "Yeniden bulma" ve "Geçici
  numara değişimi" ileri ve geri takip geçişlerinin toplamıdır; tanım bunu
  söyler. "Hakem kartları (AI)" sekmesine tanım eklenmedi; Bölüm 3–5'te yeniden
  kurulacak.
- **"?" balonu (v2/tema, 13 Kasım 2026):** kapalıyken `display: none`; görünmez
  olduğu halde sayfayı genişletiyordu (1024 px'te İşlem ekranı 7 px kayıyordu,
  telefonda sayfa genişliyordu). Açıkken `position: fixed` ve
  `ui/placeBubble.ts` onu ekranın içine yerleştirir: `align` tercih edilen kenar,
  ekran kenarına 8 px'ten fazla yaklaşmaz, yer yoksa alta/üste döner. Bu yüzden
  panelin kesmesi ya da sayfayı taşırması mümkün değil.
- **İşlem adımları:** "Sonuç hazırlama"nın analizde kendi backend aşaması yok;
  açıklaması yalnızca neyin açıldığını söyler. Momentum her yerde "deneysel"
  diye anılır, "puanlama" denmez.
- **Sonuç ekranı:** yerleşim değişmedi. Dokunulan bileşenlerin metinleri
  (`FighterHeader`, `StatPanel`, `TrackQuality`, `MomentumPanel`,
  `TrackingResult`, `ExportPanel`) `labels.ts`'e taşındı; diğerleri Bölüm 5'te.
  Demo'da "Veri kalitesi" grubu ve momentum kartı yok (veri yok).
- **Hitap:** yeni metinler ve dokunulan ekranlardaki yönergeler "sen" biçiminde.
- **Büyük harf:** sayfa `lang="tr"` olduğu için CSS büyük harfi Türkçe kurala göre
  çevirir (i → İ). Bu yalnızca sabit Türkçe arayüz etiketlerinde kullanılır; izinli
  seçiciler `frontend/tests/case-conversion.test.ts`'te. Dosya uzantıları,
  kısaltmalar, İngilizce terimler ("grappling", "Submission") ve dövüşçü adları
  yazıldığı gibi gösterilir; kodda yerele bağlı büyük harf dönüşümü yok (aynı test
  denetler). Adlar yalnızca baştaki ve sondaki boşluklar kırpılarak saklanır.

### Tema: Açık · Koyu · Sistem (v2/tema, 13 Kasım 2026)
Yukarıdaki iki bölümle çeliştiği yerde bunlar geçerlidir:
- **Seçim:** üst barda Analiz/Demo'nun yanındaki menü; varsayılan Sistem (işletim
  sisteminin teması, değişince sayfa yenilenmeden uyar). Seçim localStorage'da
  `fight-analyzer.theme` anahtarıyla saklanır; okuma ve yazma hata atarsa seçim o
  oturumda geçerli kalır. Mantık `frontend/src/app/theme.ts`; `index.html`
  içindeki küçük betik aynı kuralla `data-theme`'i ilk boyamadan önce yazar ve
  `<meta name="color-scheme">`'i günceller (dev sunucusunda CSS JS ile geldiği
  için stil yüklenmeden önceki ekran da doğru renkte). İkisini bir test aynı
  girdilerle karşılaştırır.
- **Renk rolleri:** aynı tokenın hem beyaz yazılı dolgu hem sayfadaki yazı/işaret
  olarak kullanılması koyu temada imkânsızdı (bir renk beyaza ve koyu karta aynı
  anda 4,5:1 veremez). Roller ayrıldı: dolgular (`--red`, `--red-strong`,
  `--blue`, `--warning-fill`, `--danger-fill`) iki temada aynı ve beyaz yazı
  taşır; sayfadaki köşe yazıları ve işaretleri `--red-fg` / `--blue-fg` (koyuda
  `#ff6b7a` / `#7aa5ff`); koyu yüzeydeki çubuklar `--red-on-ink` /
  `--blue-on-ink`; nötr dolgu `--primary` / `--on-primary` (açıkta siyah buton,
  koyuda beyaz buton ve siyah yazı); menü, diyalog ve bildirimler
  `--surface-raised`. Sürükle-bırak kartı da bant üstünde öne çıksın diye
  `--surface-raised`.
- **Koyu tema değerleri:** zemin `#0b0b0d`, kart `#151518`, yükseltilmiş yüzey
  `#1e1e22`, soluk dolgu ve hover `#242428` (yükseltilmiş yüzeyle aynı olunca
  menü ve diyaloglarda hover görünmüyordu); siyah bantlar (`--ink` `#141417`)
  zeminden bir ton açık ve `--ink-edge` kenarıyla ayrılır. Açık temada değişen tek renk momentum
  kutusundaki mavi (`#5b8cff`).
- **Video katmanı:** sahne, Demo sahnesi ve overlay renkleri iki temada aynıdır;
  koyu blok bunları tanımlamaz. Video üstündeki sarı uyarının ve Demo filigranının
  yazısı `--stage-on-bright`. Sahne koyu zeminle aynı renkte olduğu için
  resmin dışında `--ink-edge` kenarı alır. Boş sahnedeki dolgusuz bağlantılar
  ("Yükleme ekranına dön") sahne yazı rengini kullanır; açık temada siyah sahne
  üstünde siyah yazıydı (1,02:1). Tema değişince canvas token önbelleği temizlenir
  (`tokenVersion`) ve sahne, kırpıntılar ve önizleme sayfa yenilenmeden yeniden
  çizilir; zaman çizelgesi SVG ve CSS olduğu için kendiliğinden güncellenir.
- **Testler:** kontrast testleri iki tema için ayrı çalışır; yazı 4,5:1, köşe
  renkli grafikler (momentum çubuğu, zaman çizelgesi, ilerleme ve istatistik
  çubukları) 3:1. `tests/semantic-tokens.test.ts` aynı kuralda verilen yazı ve
  zemin çiftlerini iki temada, tanımsız `var()` kullanımını ve video sahnesinde
  temaya bağlı token kullanılmadığını denetler.
- **Zaman çizelgesi ekseni:** "%100 kırmızı", "%50", "%100 mavi" yazıları renkli
  alanın üstünde 4,5:1'in altına düşüyordu (açık temada da ≈3,3:1); kart renginde
  küçük bir zemin aldılar.
- **Skor kartı dışa aktarımı:** PNG/PDF henüz yok; geldiğinde her zaman açık
  temada üretilir (CLAUDE.md).

### Yerel güvenlik
- Yol sınırlama (`fsutil.inside`), en fazla 20 aktif analiz, analiz başına tek
  aktif dışa aktarma, yüklemeden önce boş disk denetimi, CDN'den yüklenen Swagger
  sayfası kapalı, Ultralytics telemetrisi kapalı.

## Doğrulama durumu

- v2 Bölüm 6 (Aralık 2026): resmi sonuçlarla değerlendirme hazır.
  - Araçlar: değerlendirme (`python -m fight_analyzer.eval`), kalibrasyon seti (`calibration/`), golden
    testler ve maç bazında dışarıda bırakarak ağırlık ayarı (`eval tune`).
  - Set 2 maçtan oluşuyor; ikisi de UFCStats ile karşılaştırıldı (`verified: true`, 25 Aralık 2026). Elde yalnızca
    bir raundun resmi kartı var ve iki kayıt da geliştirmede kullanıldı: sayılar gösterge, doğruluk iddiası yok.
    Ağırlıklar tasarım değerleri, "Yüksek" kapalı.
  - İlk ölçüm (`calibration/reports/latest.md`): önemli isabetlerin ≈ %7'si kesin "isabet"
    sayılıyor; tespit edilen önemli deneme toplamı resminin ≈ %74'ü (Pearson 0,90; bazı dövüşçü-rauntlarda
    fazla tespit var, bu bir yakalama oranı değil); takedown 0 / 7; yer kontrolü 0 / 534 sn (klinç dahil ≈ 4
    sn); resmi kartlı tek raunt (UFC 298 R1) uyumlu.
- Aşama 8'in tek doğrudan maç klibi `topuria-oliveira.mp4` ayar için kullanıldı (ayar seti);
  sonuçları doğruluk değildir. Elle etiketli örnek: kimlik karışması 0, hakeme kayma
  0; vuruş denemesi 10 etiketten 4 eşleşti, 6 kaçtı, 1 yanlış
  (`validation/labels`, `validation/reports`).
- Bağımsız maç görüntüleriyle doğrulama **yapılmadı**.
- v2 3b: kullanıcının Khabib–Poirier kaydı işlev denemesi ve grappling kurallarının ayarı için
  kullanıldı (yerelde): grappling'in çoğu ölçülemedi (yukarıda, "Grappling durumları...").
- Aşama 9 motoruyla (Ekim 2026) kullanıcının 9 dk Topuria–Volkanovski analizinde (yalnızca kopyada
  denendi) kartlar iki raundu Volkanovski'ye verdi (yalnızca olası temas farkıyla); 2. rauntaki
  nakavt knockdown olarak tespit edilmedi. Şimdiki motor R2'yi Topuria'ya veriyor (çok yakın) ve
  knockdown'ı "olası" sayıyor.

## Kalan işler

### Doğruluk (öncelikli)
- [ ] Ayar için kullanılmamış, doğrudan maç görüntüleriyle değerlendirme seti
  oluşturmak ve `python -m fight_analyzer.validation` ile raporlamak (benzer şort,
  tekrar/ağır çekim, uzun klinç ve yer mücadelesi içeren klipler dahil).
- [x] **Doğrulanmış iki maçla ilk ölçüm (v2 Bölüm 6, 25 Aralık 2026):** rapor ve README tablosu yenilendi. Sayılar
  "gösterge" düzeyinde; bağımsız bir ölçüm için geliştirmede kullanılmamış maçlar gerekiyor.
- [ ] **Kalibrasyon setini büyütmek:** en az 10 maçlık karışık bir set: kararlar, yakın ve bölünmüş kararlar,
  kartları açıklanmış grappling ağırlıklı maçlar, resmi 10-8 rauntlar, bitirmeyen knockdown'lar, 4. ve 5. raundu
  oynanmış maçlar. Her maç için dosya, analiz ve `eval fixtures` (nasıl: `calibration/README.md`).
- [ ] **Ağırlık ayarı:** `eval tune` hazır. Öneri için en az 6 resmi kartlı karar, 20 kartlı raunt (şu an
  doğrulanmış 1) ve dışarıda bırakılan maçlarda 2 raunt kazanç gerekir; 10-8 eşikleri en az 3 resmi 10-8 raunt
  olunca aranır. "Yüksek" güven düzeyi de koşulu sağlanınca ve onayla açılır (şu an ağırlıklar tasarım değerleri).
- [ ] Bölüm 6'da ertelenen sayılar: görülmeyen vuruş hacmi `unseen.base_catch` (şu an 0,27; ilk ölçüm 0,38 ima
  ediyor), görünürlük eşikleri ve sonucu belirsiz vuruşların olasılıkları (`strikes.unknown_*`, vuruş bazında etiket
  ister), saldırganlık ve alan kontrolü ağırlıkları (`FeatureSettings`), bitiş önerisi katsayıları (`finish.*`).
- [ ] Nakavt tespiti: düşen dövüşçünün kimliği belirsizleştiğinde/örtüştüğünde
  knockdown kaçıyor (Volkanovski KO'su, Oliveira KO'su). v2 3a: Volkanovski KO'su
  kimlik çıkarımıyla "olası, düşük güven" olarak bulunuyor; Oliveira klibinde
  denenmedi.
- [ ] Uzak/örtülü koldan atılan vuruşlar büyük ölçüde sayılmıyor (örnek yayında
  kabaca %35–40 yakalanıyor). Yerde üstten vuruş türü v2 3a'da eklendi; gerçek
  ground and pound görüntüsüyle denenmedi.
- [ ] Vuruş sonucu (v2 3a): isabet temkinli, gerçek isabetlerin çoğu "blok" ya da
  "belirsiz" kalıyor; eşikler tek yayınla ayarlandı. Sarsılma ve zorunlu geri
  çekilme gerçek bir sarsılma görüntüsüyle doğrulanmadı. Bölüm 6 ilk ölçümü
  (2 maç): 116 resmi önemli isabetten 8'i "isabet" sayıldı.
- [ ] "Olası temas" yakın mesafede çok sık çıkıyor; "olası etki" eşiği (0,3) ve
  ölçüsü gerçek etiketli verilerle ayarlanmalı.
- [ ] Grappling'de alttaki/arkadaki dövüşçü poz modelince bulunmuyor (iki dövüşçüye tek
  iskelet); Khabib–Poirier kaydında videonun %77'si "bilinmiyor" (v2 3b). 27 Kasım 2026: gizli
  rakip çıkarımı eklendi (raunt içi bilinmeyenin %13–55'i "sarılı" tahmini; ayakta / yerde
  ayrılmıyor); büyük poz modeli denendi (ikinci dövüşçü ≈ 1/3 karede, 6,6 kat süre; entegre
  edilmedi). Kullanıcı düzeltmesi (sahip, silme, eksik olay, süresiyle yer kontrolü) Bölüm 3c'de eklendi; büyük
  model GPU ile ya da ileride yeniden değerlendirilebilir. Bölüm 6 ilk ölçümü (2 maç): takedown 0 / 7,
  yer kontrolü 0 / 534 sn, submission denemesi 0 / 3.
- [x] Raunt başı saatin ilk okumasından geriye hesaplanıyor (27 Kasım 2026; işaretli, güveni
  × 0,85; Khabib–Poirier R3 elle düzeltmeye 0,47 sn).
- [x] Resmi sonuçlarla değerlendirme aracı, golden testler ve ağırlık ayarı aracı (v2 Bölüm 6).
- [ ] Yayının sonuç grafiğini (ör. "KO · R2 3:32") OCR ile okuyup bitiş önerisine eklemek. Kullanıcı
  kararı (4 Aralık 2026): Bölüm 4'te yok, gelecek iş; işçide yeni bir okuma ve yeniden işleme ister.

### Ürün
- [x] Raunt sınırlarını önerme (scorebug saati / raunt arası tespiti), elle
  düzeltme her zaman geçerli (v2 Bölüm 2a).
- [ ] OCR'sız raunt arası tespitini gerçek bir yayın arasıyla denemek (örnek
  videoda aralar kesilmiş).
- [ ] Farklı yayıncıların scorebug'larıyla (üst bant, farklı saat biçimleri,
  onda bir saniye gösterimi) denemek; yalnızca UFC yayınıyla denendi.
- [ ] Tek seçimle kamera yakın çekime geçince kimlik uzun süre belirsiz kalıyor;
  uygulama bu durumda düzeltme noktası önermiyor.
- [ ] Submission girişimi yalnızca "olası" boyun sarma; yerde pozisyon yalnızca üst / alt
  (guard, mount, sırt yok); kafes konumu ölçülmüyor (v2 3b).
- [ ] Eski analizlerde "olası etki" ölçümü yok; yeniden seçim gerektiriyor — tek
  tıkla "hareket analizini yenile" düğmesi eklenebilir.
- [x] Dışa aktarılan MP4'e raunt skorları katmanı (v2 Bölüm 5c: isteğe bağlı "Skor şeridi").
- [ ] Analiz ve dışa aktarmaları arayüzden silme.
- [ ] README'nin eski aşamalardan kalan teknik bölümleri güncellenmeli (ör. "Veri sözleşmeleri" başlığı şema
  v1.14.0 diyor, güncel sürüm 2.3.0; "Kontroller" listesi ve sayıları).

### Bölüm 5 için arayüz notları (12 Kasım 2026)
- [x] Yan paneldeki uzun metrik etiketleri ("İLERLEME / GERİ ÇEKİLME", "TAHMİNİ
  KONTROL SÜRESİ") büyük harf yerine cümle düzeninde yazılsın. (5a: paneller kalktı, `StatPair` cümle düzeninde.)
- [x] Olay listesindeki % sütununa "Güven" başlığı gelsin (5a) (şu an başlıksız
  yüzde; açıklaması yalnızca fareyle üstüne gelince görünüyor).
- [x] Zaman çizelgesinin sağındaki "%100 kırmızı", "%50", "%100 mavi" etiketleri
  üst üste biniyor. (5a: eğrinin dışında ayrı sütun.)
- [x] Sonuç üst kartındaki momentum kutusu geçici olarak koyu ve küçük (5a: "Olaylar ve momentum" sekmesine taşındı); alan
  yeniden kurulurken dövüşçü adları odakta kalsın, pay kazanma olasılığı gibi
  okunmasın.
- [x] Üretim derlemesinin ana parçası 503 kB (5a: sonuç ekranı ayrı parça, ana parça 392 kB) (Bölüm 4c'de eklenen hakem metinleriyle
  500 kB sınırını geçti; Vite uyarı veriyor, derleme geçiyor). Sonuç ekranı yeniden
  kurulurken ele alınsın, ör. sonuç ekranı ya da hakem sekmesi `import()` ile ayrı parçaya
  (kullanıcı kararı, 5 Aralık 2026: Bölüm 5'e bırakıldı).

### Altyapı
- [ ] GPU (CUDA) yolu bu makinede denenemedi; NVIDIA kartlı bir makinede ölçülmeli.
- [ ] 60 dakikalık video uçtan uca çalıştırılmadı (CPU'da poz ≈5 saat).
- [ ] `httpx2` kurulmadı (Starlette test istemcisi uyarı veriyor; kurulum izni
  verilmemişti).
