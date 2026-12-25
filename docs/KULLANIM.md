# MMA Fight Analyzer — Kısa kullanım kılavuzu

Kayıtlı bir MMA maç videosunu **bu bilgisayarda** analiz eder: iki dövüşçüyü
video boyunca izler, iskeletleri videonun üzerine çizer, vuruş denemelerini ve
olası büyük olayları işaretler, hareket istatistiklerini ve **deneysel**
momentumu gösterir, sonucu MP4/CSV/JSON olarak dışa aktarır.

## 1. Kurulum ve başlatma

Gerekenler: Windows 10/11 (64 bit), [Python 3.14](https://www.python.org/downloads/),
[Node.js](https://nodejs.org) 22.12 veya üstü. Disk: kurulum CPU sürümüyle
≈ 1,3 GB (ölçüldü; CUDA'lı PyTorch birkaç GB daha ister); ayrıca videolar ve
önbellek için yer — yükleme, dosyanın iki katı + 2 GB boş alan yoksa reddedilir.

1. Proje klasöründe **`start.cmd`** dosyasını çift tıklayın (ya da komut
   satırında çalıştırın).
2. İlk çalıştırmada kurulum kendiliğinden yapılır: Python paketleri, arayüz
   paketleri ve poz modeli indirilir. **İnternet yalnızca bu adımda gerekir.**
3. Hazır olunca tarayıcı <http://127.0.0.1:5173> adresinde açılır. Kapatmak
   için komut penceresinde **Ctrl+C**.

Sunucular yalnızca `127.0.0.1` üzerinde dinler; aynı ağdaki başka cihazlar
erişemez. Videolar, sonuçlar ve dışa aktarılan dosyalar bilgisayardan çıkmaz;
analiz sırasında hiçbir dış bağlantı kurulmaz (Ultralytics çevrimdışı modda
çalışır, telemetri kapalıdır).

### Poz modeli

- Varsayılan model: `yolo26s-pose.pt` (resmi Ultralytics sürümü, SHA-256 ile
  doğrulanır). Kurulum bunu `data/models/` klasörüne indirir.
- Raunt saatini okuyan OCR modeli (PaddleOCR PP-OCRv5, Apache-2.0) de kurulumda
  `data/models/ocr/` klasörüne indirilir; elle:
  `..\.venv\Scripts\python.exe -m fight_analyzer.broadcast.ocr_model`
  (`backend` klasöründe). Yoksa analiz durmaz; saat okunmaz ve raunt
  sınırlarını elle girersin.
- Model eksik ya da bozuksa analiz "Poz modeli … bulunamadı" hatasıyla durur;
  analiz sırasında kendiliğinden indirme yapılmaz. Elle indirmek için:

  ```bash
  cd backend
  ..\.venv\Scripts\python.exe -m fight_analyzer.pose.models yolo26s-pose.pt
  ```

- Daha hızlı ama daha az hassas model: `yolo26n-pose.pt` (aynı komutla indirin,
  sonra `FA_POSE_MODEL=yolo26n-pose.pt` ortam değişkeniyle başlatın).

### İşlem birimi (CPU/GPU)

Uyumlu bir NVIDIA ekran kartı ve sürücüsü varsa kurulum CUDA'lı PyTorch kurar
ve analiz GPU'da çalışır; yoksa CPU kullanılır. `FA_DEVICE=cpu` CPU'yu zorlar,
`FA_DEVICE=cuda` istenip GPU yoksa CPU'ya geçilir ve bu durum sağlık
ekranında ("Sistem hazır" düğmesi) yazar. Ölçülen hızlar için bölüm 6'ya bakın.

### Tema

Üst bardaki güneş/ay/ekran simgesi Açık, Koyu ve Sistem seçeneklerini açar.
Sistem (varsayılan) bilgisayarın açık/koyu ayarını izler. Seçim bu tarayıcıda
saklanır. Video ve üzerindeki iskelet ve efekt renkleri iki temada aynıdır.

## 2. Analiz adımları

1. **Yükleme:** Videoyu sürükleyip bırakın ya da seçin (MP4, MOV, MKV, AVI,
   WEBM, M4V; en fazla 8 GB ve 60 dakika, en çok 3840×2160). Dosya önce
   tarayıcıda, sonra sunucuda FFmpeg ile doğrulanır.
2. **İşlem:** Video analiz kopyasına dönüştürülür ve her karede tüm kişilerin
   pozu çıkarılır. Aşamalar alt alta durum ikonu ve ilerlemeyle görünür; altında
   toplam ilerleme ve o anki aşamanın tahmini kalan süresi yazar. "İptal" bir
   onay penceresi açar; başarısız/iptal edilmiş iş "Analizi yeniden başlat" ile
   sürdürülebilir (önbellekteki adımlar tekrar yapılmaz).
3. **Dövüşçü seçimi:** Önerilen bir karede önce kırmızı, sonra mavi köşedeki
   dövüşçüye tıklayın: karedeki kutuya ya da altındaki "Bu karedeki kişiler"
   listesinde kişinin büyük karesine (klavyede Tab ile karelere gelip Boşluk).
   Seçilen kare köşe renginde çerçeve ve rozet alır. Dövüşçü adlarını sağdaki
   köşe satırlarında adın üstüne tıklayarak değiştirin (Enter kaydeder, Esc
   vazgeçer); adlar seçimle birlikte kaydedilir. Kamera değişiminden sonra
   kimlik karışırsa o karede düzeltme seçimi ekleyin ("Bu karede görünmüyor"
   da seçilebilir).
   **Maç ayarları** kartı (kişilerin altında): raunt sayısını (3 / 5) ve
   şampiyonluk maçını seç. Kart, yayın grafiğindeki (scorebug) saatten bulunan
   raunt sınırlarını kaynağı ve güveniyle gösterir; bunlar AI tahminidir.
   Saat bulunamazsa ya da yanlış yer okunduysa "Saat alanını düzelt" ile karede
   saatin etrafına dar bir dikdörtgen çiz (klavyede ok tuşları kaydırır, Alt+ok
   boyutu değiştirir) ve kaydet; yalnızca saat yeniden okunur, seçimlerin
   korunur. Scorebug'da okunan adlar yalnızca öneridir: "Öneriyi uygula" yalnızca
   adı girilmemiş köşeyi doldurur, yazdığın adın üstüne yazmaz (soldaki ad
   kırmızı köşeye önerilir).
4. **Sonuç:** Üstte **skor şeridi** (solda kırmızı, sağda mavi köşe; her raunt
   sütununda üç sanal hakemin skoru, raundu alanın renginde bir nokta, rauntların hemen
   yanında hakem toplamları). Girdiğiniz ya da onayladığınız bir bitişte maçın bittiği
   raunt puanlanmaz: hücresinde yöntem ve süre yazar (ör. "KO/TKO 3:32"), sonraki
   rauntlar soluk "yapılmadı" görünür ve toplamlar tamamlanan rauntları sayar ("R1
   sonuna kadar"); teknik kararda yarım raunt yine puanlanır. Şeridin altında **karar satırı** (ör. "… kazandı · KO/TKO · R2 3:32"; onay
   bekleyen bir bitiş önerisi "onay bekliyor" diye yazılır). Şeritteki bir raunda
   tıklayınca video o raundun başına gider; adlar şeritte düzenlenir, "Tarafları
   değiştir" ve "Dövüşçüleri yeniden seç" de oradadır. Ortada video ve iskeletler,
   yanında **raunt kartı**: oynatılan raunt ve kalan süre (scorebug saatinden; saat
   okunamadıysa "≈" ile, dışlanan bölümler düşülerek), **"Şu an önde"** ve olasılığı,
   hasar / baskınlık / süre için iki taraflı üç çubuk (ince çizgi 10-8 düzeyi). Bu
   oynatma anına kadar olanlardan bir AI tahminidir; raunt bitince üç hakemin skoru ve
   kararı veren kriter görünür, "Neden?" gerekçeleri açar (bir zamana tıklayınca video
   oraya gider). Videonun altında zaman çizelgesi, en altta sekmeler: Özet · Hakem
   kartları (AI) · İstatistikler · Olaylar ve momentum · Veri kalitesi · Dışa aktar.
   **Sonucu gizle** varsayılan olarak açıktır: maçı izlerken sonuç önceden görünmez. Bir
   raundun kartları o raundun sonunu gösterdiğinizde, maçın sonucu ve toplamlar sonucun
   anına (onaylı bitişin raunt sonu, yoksa videonun sonu) geldiğinizde açılır; o ana kadar
   karar satırında "Sonuç gizli" yazar. "Sonucu göster" hepsini hemen açar, "Sonucu gizle"
   yeniden gizler (izlenen kısım sıfırlanır; sonucu geçmişseniz video sonucun açıldığı
   raundun başına döner, sonuç ancak yeniden oynatılınca açılır). Tercih analiz başına hatırlanır; geçmiş
   listesinde de sonuç ancak açıldıysa görünür. Zaman çizelgesi, olaylar ve istatistikler
   her zaman bütündür. Sonucun anına gelince videonun üstünde **karar kartı** açılır:
   kazanan, yöntem ve süre, üç hakemin toplamı, kısa gerekçe ve güven; "Kartları incele",
   "Tekrar izle", "Dışa aktar". Esc ya da "Kapat" kapatır, karar satırındaki "Karar kartı"
   yeniden açar.
   Olay listesinde bir olaya tıklayınca video olaydan 1 sn önceye gider. Kısayollar:
   Boşluk oynat/duraklat, ←/→ 5 sn (Shift ile 1 sn), `,` `.` bir kare, S iskelet,
   E olay efektleri, D mesafe, F tam ekran. Deneysel momentum "Olaylar ve momentum"
   sekmesinde ve zaman çizelgesindeki eğridedir; kazanma olasılığı değildir.
   **"Veri kalitesi"** sekmesindeki **Kapsam** seçici aralığı belirler: **Şu ana
   kadar** (videonun başından oynatma anına), **Raunt** (seçtiğiniz rauntun tamamı) ya
   da **Tüm maç**. Her kutunun altında aralık yazar. Sekme aynı aralık için iki dövüşçünün ne kadar
   ölçülebildiğini, belirsiz süreyi ve güveni düşüren nedenleri (eksik görüntü,
   uzak ya da kötü kamera açısı, örtüşen dövüşçüler, düşük görüntü kalitesi)
   gösterir. Momentum kapsamdan etkilenmez; her zaman oynatma anındaki değerdir.
   Olay listesinde **"Kime ait belirsiz"** etiketi, olay anında kimlik güveninin
   düşük olduğunu söyler: olay hiçbir dövüşçünün sayımına ve momentuma girmez;
   "İstatistikler" sekmesinde ayrıca "Kime ait belirsiz: N olay" yazar. Kamera
   kesiminden hemen sonra dövüşçüler iç içe görünüyorsa kimlik, dövüşçüler
   birkaç kare ayrı görülene kadar düşük güvenli ("Örtüşme") sayılır.
   **"Görünmeyen grappling (tahmini)"** satırları ve **"Gizli rakip çıkarımı"**
   etiketi: dövüşçüler sarılınca poz modeli çoğunlukla ikisine tek iskelet verir
   ve biri ölçülemez. Az önce yakın oldukları ya da görünen dövüşçü yerde olduğu
   için o sürede sarılı oldukları tahmin edilir (ayakta mı yerde mi olduğu
   söylenmez). Bu bir ölçüm değildir: sayımlara, kontrol süresine ve momentuma
   girmez; zaman çizelgesinde kesikli çerçeveyle gösterilir.
   **Olayları düzeltme:** her olayın yanındaki **"Düzelt"** ile sahibini (bir
   "Kime ait belirsiz" olayın sahibini belirlemek dahil), vuruşun sonucunu ve hedefini
   değiştirin ya da **"Olay değil (sil)"** ile yanlış tespiti çıkarın (listede üstü
   çizili kalır, hiçbir yere sayılmaz). Listenin başındaki **"Olay ekle"** kaçan bir
   olayı, **"Görünür hasar"** kesik ya da şişlik gibi bir hasar işaretini oynatma anına
   ekler. Düzeltmeler tespitten ayrı saklanır ve **"Geri al"** ile kaldırılır; sayımlar,
   istatistikler, hakem kartları ve momentum hemen güncellenir. Analiz yeniden
   işlenince düzeltmeler olaylarını yeniden bulur; bulunamayanlar listenin altında
   "karşılığı bulunamayan" olarak durur.
   **"İstatistikler" sekmesi:** tüm maçın, seçilen raundun ya da oynatma anına kadarki
   aralığın raunt istatistikleri iki köşe yan yana (önemli vuruşlar, dakikada önemli
   deneme ve hedefleri, hasar, grappling, baskınlık, saldırganlık, alan kontrolü,
   hareket ve baskı, veri kalitesi). Hepsi AI tahminidir; güveni düşük değerler
   "belirsiz" işaretlidir.
5. **Dışlanan bölümler (tekrar, raunt arası, giriş, maç sonrası):** Dövüş
   süresi olmayan bölümler otomatik dışlanır ve zaman çizelgesinin altındaki
   **"Dışlanan bölümler"** listesinde "otomatik" etiketi, nedeni, güveni ve
   dayanağıyla görünür (ör. "raunt sınırlarının dışında", "scorebug ekranda yok,
   dövüş saati durdu"). Yanlış olanı **"Geri al"** ile tek tıkla dövüş süresine
   geri katın; **"Yeniden dışla"** ile yeniden dışlayın. Otomatik bulunmayan bir
   bölümü **"Bölüm dışla…"** ile başlangıç ve bitiş karesini seçerek elle
   dışlayın. Dışlanan bölümdeki olaylar listede "Dışlandı" etiketiyle kalır ama
   sayılmaz ve puan üretmez; ilerleme/kontrol süresi ve ölçülen süre birikmez;
   momentum bölüm boyunca donar. Listenin altında kaç olayın sayılmadığı yazar.
   Raunt sınırını değiştirince dövüş dışı bölümler de onunla birlikte değişir.
   Bunlar AI tahminidir: maçın bittiği videodan kesin anlaşılamıyorsa (ör.
   nakavttan sonra scorebug kayboldu) "Maç sonrası" düşük güvenle gelir; maçın
   bitişini "Maç bilgileri"ne girerseniz kesinleşir.
6. **Dışa aktarma:** "Dışa aktar" sekmesinde videoya işlenecek göstergeleri
   seçip başlatın. İş arka planda çalışır; bu sırada videoyu izlemeye devam
   edebilirsiniz. Bitince MP4, CSV ve JSON indirme düğmeleri çıkar. İsteğe bağlı
   **Skor şeridi** (varsayılan kapalı) videonun üstüne AI hakem kartlarını işler: her
   raundun hücresi raunt bitince dolar, toplamlar ve bitiş sonucun anında açılır (kararla
   biten maçta son raundun bitişinde).
   **Hemen indir** bölümündeki dosyalar o anda, ekrandaki sonuçtan hazırlanır: **skor
   kartı** (PNG ve PDF; A4, baskıya uygun, her zaman açık tema), **raunt
   istatistikleri** (CSV; raunt başına AI kartları, güven, veri kalitesi ve iki
   dövüşçünün istatistikleri) ve **hakem sonucu** (JSON; kendi kartınız ve resmi sonuç
   dahil). "Sonucu gizle" açıkken skor kartı önizlemesi de gizlidir; indirilen dosyalar
   sonucu içerir.

## 3. Çıktılar nerede?

| Ne | Konum |
|---|---|
| Yüklenen videolar | `data/uploads/<sha256>/` (aynı dosya bir kez saklanır) |
| Analiz kopyası, pozlar, kimlikler, olaylar, momentum | `data/cache/…` (yeniden kullanılır) |
| Dışa aktarılan MP4 / CSV / JSON | `data/jobs/<dışa-aktarma-no>/` (`overlay.mp4`, `metrics.csv`, `analysis.json`); indirince tarayıcının indirme klasörüne de kopyalanır |
| İş kayıtları | `data/jobs.sqlite3` |
| Poz modelleri | `data/models/` |

Tüm veriyi silmek için uygulamayı kapatıp `data` klasöründeki `uploads`,
`cache` ve `jobs` klasörlerini ve `jobs.sqlite3` dosyasını silebilirsiniz
(`models` kalabilir).

## 4. Momentum ne demek?

Momentum **deneysel bir göstergedir, kazanma olasılığı değildir.** Ölçülen
olaylardan puan toplanır, her puan 20 saniyede yarıya iner:

- vuruş denemesi (yumruk, diz) 1 · tekme denemesi 1,3 · olası temas +0,3
- rakibe doğru ilerlenen her saniye 0,2 · tahmini yer kontrolünün her saniyesi 0,5
- yeterli kanıtı olan olası knockdown 4 · olası takedown 2,5

Kırmızı payı = 100 × (kırmızı puan + 4) / (iki tarafın puanı + 8); mavi = 100 −
kırmızı. Veri yokken %50/%50 görünür. Ağırlıklar başlangıç tasarım
değerleridir, spor bilimiyle doğrulanmış değildir. "Olaylar ve momentum"
sekmesi her puanın nereden geldiğini ve seçili olayın payı ne kadar
değiştirdiğini gösterir. Dövüşçülerden biri ölçülemediğinde "Veri yetersiz"
yazar ve yeni olay üretilmez.

## 4a. Hakem kartları (AI tahmini)

"Hakem kartları (AI)" sekmesinde her raundun bölümünde faz dağılımı (mesafe, klinç, yer),
kırmızı ve mavinin karşılaştırmalı istatistikleri, üç hakem ve gerekçeleri, hasar ve güreş
üstünlüğü, önemli anlar (küçük görüntü; tıklayınca video o ana gider) ve **veri kalitesi
rozeti** (İyi / Orta / Düşük ve nedeni, ör. "ölçülemeyen süre %40") vardır. Rozet puana
girmez; düşük veride güven düzeyi ayrıca düşer.

Sonuç ekranındaki skor şeridi, **"Özet"** ve **"Hakem kartları (AI)"** sekmeleri her rauntu ABC'nin 2025 puanlama
kriterlerine (hasar, baskınlık, süre) ve 10-Point Must sistemine göre üç sanal hakemle
puanlar. **Bu bir AI tahminidir; resmi hakem kararı ya da resmi maç sonucu değildir.**
Momentum puanlamada kullanılmaz.

**Önce maç bilgilerini kontrol edin** ("Özet" sekmesinin altındaki "Maç ayarları" ve
"Maç bilgileri"):
- *Raunt sayısı* (çoğu maçta 3, şampiyonluk maçında 5): "Maç ayarları"nda.
- *Raunt sınırları:* scorebug saati okunabildiyse otomatik bulunur
  ("scorebug saatinden", güven yüzdesiyle). Rauntun ilk saniyelerinde saat bir
  grafiğin altında kaldıysa başlangıç saatin ilk okunduğu andan geriye
  hesaplanır; satırda "başı saatten geriye hesaplandı" yazar ve güven biraz
  düşüktür. Düzeltmek için sınırı zaman
  çizelgesinde sürükle ya da tutamacı seçip ok tuşlarıyla kaydır (Shift ile
  5 sn, Delete rauntu siler); "Raunt ekle (şu andan)" oynatma anından bir
  raunt ekler. Dokunduğun raunt "elle girildi" olur ve **otomatiği her zaman
  ezer**; "Otomatiğe dön" geri alır. Saat okunamadıysa rauntları buradan ya da
  zaman çizelgesinden gir; raunt sınırları yalnızca bu ikisinden düzenlenir (daha
  önce elle girilmiş sınırlar olduğu gibi kalır).
  **Raunt sınırı yoksa her raunt "Puanlanamadı" görünür** (tüm video bir raunt
  sayılmaz); "Raunt sınırlarını girin" (raunt kartında ve Hakem kartları sekmesinde) Maç ayarlarına götürür.
- Eski bir analiz açılınca "Bu analiz eski sürümle yapıldı — yeniden işle"
  bandı çıkar; "Yeniden işle" eksik adımları ekler (pozlar önbellekten gelir,
  kaynak video dosyası gerekir).
- *Maç nasıl bitti?* KO/TKO (video ikisini ayıramaz), KO, TKO, submission, diskalifiye,
  hakem/doktor durdurması, no contest, kasıtsız faulle durdurma ya da puan kararı.
  Bitişte kazananı da seçin; kasıtsız faulle durdurmada durduğu rauntu girin.
- *Puan kesintileri* (faul nedeniyle hakemin aldığı puanlar): o rauntta cezalı
  dövüşçünün skorundan düşülür (kazanana kesinti 10-9'u 9-9, kaybedene 10-8 yapar).
  Raunt kartındaki **Kesinti ekle** oynatılan raundu doldurur (dövüşçü, puan, not);
  **Görünür hasar ekle** oynatma anına görünür hasar bayrağı koyar.

**Kendi kartın.** "Hakem kartları (AI)" tablosunda her raundu bir hakem gibi
puanlayabilirsiniz (10-10, 10-9, 10-8, 10-7). Kesintiler sizin kartınızdan da düşülür.
AI paneliyle farklı kazanan verdiğiniz rauntlar vurgulanır. Kendi kartınız sizin
girdiniz olduğu için "Sonucu gizle" açıkken de görünür; AI ile karşılaştırması ise o
raundun kartları açılınca görünür.

**Resmi sonuç.** "Özet" sekmesinde resmi sonucu (yöntem, kazanan, raunt, süre ve
isteğe bağlı üç resmi hakem kartı; raunt skorları kırmızı köşe önce, yalnızca 10-10, 10-9,
10-8, 10-7 ve tersleri) girebilirsiniz. Ayrı bir kayıttır, AI kartlarını
değiştirmez; girildiyse **AI ile uyum** özeti çıkar (kazanan, yöntem, raunt raunt ve
iki tarafın da puanladığı rauntlarda toplamlar). Maç bilgilerine bitiş girilmemişse
**Bitişi resmi sonuçtan uygula** onu oraya yazar. "Sonucu gizle" açıkken resmi sonuç da
AI sonucu gibi gizlidir. Kendi kartınız ve resmi sonuç kişiye aittir: "Tarafları
değiştir" onları dövüşçüyle birlikte taşır.

**Bitiş önerisi.** Kayıt erken bitiyorsa (son raunt süresinden önce bitti, saat
durdu, ardından dövüş yok, hemen önce olası knockdown ya da submission girişimi)
karar satırında "Bitiş önerisi … onay bekliyor", "Özet" sekmesinin başında "Bitiş tespit edildi: R2 3:32, KO/TKO" yazar. Bu bir öneridir;
onaylanana kadar hiçbir şeyi (dışlanan bölümler, momentum, kayıtlı maç bilgileri)
değiştirmez. **Onayla** yöntemi ve kazananı sorar: video KO ile TKO'yu ayıramaz
(knockdown KO demek değildir), bu yüzden "KO/TKO" seçili gelir; biliyorsanız KO
ya da TKO'yu seçin. Kazanan videodan çıkarılamadıysa onu da siz seçersiniz.
**Düzelt** öneriyi "Maç bilgileri" formuna alır; raunt, süre ve yöntemi düzeltip
kaydedin. Süre scorebug saatinden, saat yoksa rauntun videodaki dövüş süresinden gelir.

**Nasıl puanlanır?**
1. **Etkili teknikler** (hasar, baskınlık, süre): her dövüşçünün etkinliği anlık
   hasar (knockdown, ağır kafa vuruşu, sarsılma, zorunlu geri çekilme, submission
   tehlikesi), kümülatif hasar (isabetli önemli vuruşlar azalan getiriyle, çıktı
   düşüşü, görünür hasar) ve baskınlık × süre (aktif kontrol, tek taraflı süre,
   takedown, ters çevirme, submission girişimi) toplamıdır. Pasif kontrol çok az
   değer taşır; savunma puanlanmaz; deneme sayısı tek başına raunt kazandırmaz.
2. Etkili tekniklerde fark yoksa **saldırganlık** ya da **alan kontrolü**: farkı
   büyük olan belirler, aralarında sıra yoktur.
3. Tamamlanmış raunda **10-10 verilmez**: fark çok küçükse eşitlik bozulur ve raunt
   "çok yakın" işaretlenir. 10-10 yalnızca yarım kalan rauntta olur.
4. **10-8** önemli hasar ister (ya da ciddi baskınlık, bir miktar hasar ve rakibin
   neredeyse hiç ofansı olmaması); hasarsız baskınlık 10-8 olmaz. **10-7** hasarda
   ve baskınlıkta ezici üstünlük içindir.

**Üç sanal hakem** aynı kuralları farklı ağırlıklarla uygular: Hakem A kural metni,
Hakem B hasar odaklı, Hakem C hacim ve kontrol. Kartlar birleşince **oybirliği**,
**bölünmüş** ya da **oy çokluğu kararı** (ve beraberlik türleri) çıkar. Kasıtsız
faulle durdurmada yeterli raunt tamamlandıysa (3 rauntluk maçta 2, 5 rauntlukta 3)
teknik karar, yoksa sonuçsuz.

**Raunt kartı ne der?**
- Skor ve kazanan: üç hakemden en az ikisinin verdiği.
- **"Ölçülemedi":** rauntun grappling'i çoğunlukla görülemedi (sarılınca poz modeli iki
  dövüşçüye çoğu zaman tek iskelet veriyor). En olası skor ayrıntıda durur, güveni
  düşüktür; maçın sonucunu değiştirebiliyorsa kazanan açıklanmaz ("Kesin tahmin yok").
- **"Puanlanamadı":** raunt kayıtta yok, tamamı dışlandı ya da hiçbir ölçüm dövüşçüleri
  ayırmadı.
- Kayıt planlanan mesafeye varmıyor ve bitiş yoksa resmi kazanan gösterilmez: "Kayıt
  tamamlanmadı — R2 sonunda kartlarda önde: X".

**Güven** 300 örnekli bir Monte Carlo'dan gelir: olaylar kendi güvenleriyle, sahiplik
kendi güveniyle örneklenir; gösterilen yüzde, hakem panelinin aynı sonucu verdiği
örneklerin payıdır. Görünürlük farkı (kameraya sırtı dönük dövüşçünün kaçan vuruşları),
sonucu belirsiz vuruşlar ve "Kime ait belirsiz" olaylar güveni düşürür, skoru
değiştirmez. "Yüksek" düzey kapalıdır, düzey en fazla "Orta" gösterilir; açılması için resmi
sonuçlarla doğrulama koşulu (bölüm 7a) ve onay gerekir. Raunt ayrıntısında her hakemin gerekçeleri (tıklanabilir kanıt
anlarıyla), hasar ve güreş üstünlüğü, en etkili saldırılar ve veri kalitesi listelenir.

Komut satırında aynı sonuç: `python -m fight_analyzer.judging <iş_no>` (`--json` ile
tamamı). Dışa aktarılan JSON'da `judging` alanında durur; onaylı bir bitişin puanlanmayan
raundu `judging.stopped_round` ile işaretlidir (tahmini ayrıntı için `rounds` içinde kalır).

## 5. Bilinen sınırlamalar

Bu sonuçlar tek kameralı 2B poz tahminine dayanır; derinlik ve temas
doğrudan ölçülmez. Görülen sorunlar (ayar için kullanılan klipte elle etiketli
küçük örnekten; ayrıntı ve sayılar `validation/` klasöründe):

- **Uzak/örtülü kol:** Vuran kol diğer dövüşçünün arkasında kalırsa deneme
  kaçabilir (örnekteki nakavt vuruşu bulunamadı).
- **Yerde üstten vuruşlar:** Kurallar ayakta, rakibin üst gövdesine uzanan
  denemeler için ayarlı; yerdeki dövüşçüye üstten atılan vuruşların çoğu sayılmaz.
- **"Olası temas" vurulduğu anlamına gelmez:** Yalnızca uzvun görüntüde rakiple
  örtüştüğünü söyler.
- **Çok yakın temas ve hakem:** Dövüşçüler ve hakem üst üste binince poz
  modeli birleşik ya da eksik kutu üretebilir; kimlik kısa süre "belirsiz"
  olur ya da birleşik kutuya bağlanabilir. Zaman çizelgesi ve "Veri kalitesi"
  sekmesi bu aralıkları gösterir.
- **Kamera değişimleri ve yakın çekimler:** Kimlik görünüme göre kurulur; çok
  benzer görünen dövüşçüler (benzer şort rengi) bu klipte denenmedi.
- **Tekrar/ağır çekim** yayın sinyallerinden (scorebug'ın kaybolması, saatin
  durması, logo geçişi, ağır çekim; en az ikisi) otomatik dışlanır. Yöntem tek
  bir örnek yayın ve sentetik bir kliple ayarlandı, bağımsız kayıtla
  doğrulanmadı; scorebug'ı olmayan yayınlarda çoğu tekrar bulunamaz. Listeyi
  gözden geçirin, eksik olanı elle dışlayın.
- **Doğruluk:** Ayardan bağımsız, doğrudan maç görüntüleriyle doğruluk ölçümü
  henüz yapılmadı. Kendi kliplerinizde denemek için bölüm 7'ye bakın.

## 6. Ölçülen işlem süreleri (bu bilgisayar)

Ölçüm: Intel Core i5-12450H (8 iş parçacığı), yalnızca CPU, 1280×720 video,
model girişi 640 px. GPU bu bilgisayarda olmadığı için GPU süresi ölçülmedi.

| İş | Ölçülen |
|---|---|
| Poz, `yolo26s-pose.pt` (varsayılan) | 148–172 ms/kare (327 karelik klip, 5 koşu); 30 fps'lik 1 dakika ≈ 4,5–5 dk |
| Poz, `yolo26n-pose.pt` | 68 ms/kare; 30 fps'lik 1 dakika ≈ 2 dk |
| 5 dk 28 sn video (9842 kare), varsayılan model | poz ≈ 30 dk (başka işlerle aynı anda), kimlik + olaylar + momentum 2,3–2,7 dk, MP4 dışa aktarma 4–4,5 dk |
| Raunt tespiti ve tekrar ayıklama (scorebug, 9 dk 1080p yayın, 14 Kasım 2026) | ≈ 60–65 sn (poz süresinin ≈ %2'si; tekrar ayıklama eklenince artmadı); eski analizi yeniden işleme toplam ≈ 75 sn |
| Aynı videoyu yeniden yükleme | 0,1 sn (video kopyası ve pozlar önbellekten) |
| Dövüşçüleri yeniden seçme / taraf değiştirme | saniyeler (pozlar yeniden çıkarılmaz) |
| Bölüm dışlama, otomatik bölümü geri alma, raunt sınırı düzenleme (14 Kasım 2026) | anında (momentum ≈ 0,1 sn, sonuç ekranı açık kalır) |
| Olay düzeltme ya da geri alma (4 Aralık 2026) | ≈ 0,1 sn (momentum dahil); raunt istatistikleri raunt başına birkaç ms |
| Bellek (5,5 dk video) | en yüksek ≈ 780 MB (poz aşaması, model yüklü) |

Süre video uzunluğuyla doğru orantılıdır; sayfadaki ilerleme çubuğu ölçülen
hızdan kalan süreyi tahmin eder.

## 7. Kendi klibinizle doğrulama

Bir analiz bittikten sonra (backend klasöründe):

```bash
..\.venv\Scripts\python.exe -m fight_analyzer.validation sheet <analiz-no> --every 10
```

`data/validation/<analiz-no>/` klasöründe numaralı kutulu kareler ve bir
etiket şablonu oluşur. Şablona her karede kırmızı/mavi dövüşçünün ve hakemin
kutu numarasını, vuruş denemelerinin karesini yazın; `role` alanını
klip ayar için hiç kullanılmadıysa `evaluation` bırakın. Sonra:

```bash
..\.venv\Scripts\python.exe -m fight_analyzer.validation report <analiz-no> etiketler.json
```

Rapor kimlik karışması, hakeme kayma, belirsiz takip, eşleşen/kaçırılan/yanlış
vuruş sayılarını verir. Küçük örneklerde yüzde değil sayı raporlanır.

## 7a. Resmi sonuçlarla değerlendirme (kalibrasyon)

Hakem motorunun gerçek maçlarda ne kadar tuttuğu, resmi sonuçlar ve resmi istatistiklerle ölçülür.
Maçlar `calibration/fights/` klasöründe JSON dosyaları olarak durur. Hangi alanların nasıl
doldurulacağı [calibration/README.md](../calibration/README.md)'de; puanlamanın nasıl yapıldığı ve
bugünkü doğruluk tablosu README'nin "Nasıl puanlar?" ve "Model kartı ve doğruluk" bölümlerinde.

Kısaca (backend klasöründe):

1. Maçı uygulamada analiz edin; rauntları ve köşeleri kontrol edin.
2. Dosyanın iskeletini yazın:

   ```bash
   ..\.venv\Scripts\python.exe -m fight_analyzer.eval new --job <analiz-no>
   ```

   Sonra şunları girin:
   - etkinlik adı ve tarih (YYYY-AA-GG);
   - resmi sonuç;
   - yayımlanmışsa hakem kartları (kırmızı ve mavi puanlar raunt sırasıyla);
   - UFCStats'in raunt istatistikleri ("26 of 52", "3:39").
3. Dosyayı denetleyin:

   ```bash
   ..\.venv\Scripts\python.exe -m fight_analyzer.eval --fight <kısa-ad> --no-write
   ```

4. Sayıları resmi kaynakta kontrol edince dosyada `"verified": true` yapın.
5. `..\.venv\Scripts\python.exe -m fight_analyzer.eval` raporu (`calibration/reports/latest.md`) ve
   README'deki doğruluk tablosunu yazar. `... eval fixtures` maçın golden fixture'ını yazar.
6. Yeterli doğrulanmış maç olunca `... eval tune` ağırlıkları dener. Öneri yalnızca onaylı eşikler
   sağlanırsa yazılır ve varsayılan olması onay ister. Rapor "Yüksek" güven düzeyinin koşulunu da yazar:
   AI'nın kazanana en az %90 olasılık verdiği, düzeyi başka bir nedenle sınırlanmayan en az 15 raunt ve
   bunların en az %85'inde resmi kazanan aynı. Koşul sağlansa da "Yüksek" ancak onayla açılır.

Değerlendirme veri klasörünüze yazmaz; iş veritabanının bir kopyasını okur. Uygulama o sırada
video işliyorsa kopya birkaç saniye arayla yeniden denenir. Rapordaki her AI sayısı tahmindir; az
örnekten çıkan sayılar "gösterge" olarak işaretlidir.

## 8. Sorun giderme

| Mesaj | Ne yapmalı |
|---|---|
| "… portu kullanımda" | Uygulama zaten açık olabilir; kapatın ya da `FA_API_PORT` / `FA_WEB_PORT` ile başka port verin. |
| "Python 3.14 bulunamadı" / "Node.js bulunamadı" | İlgili programı kurun, `setup.cmd` çalıştırın. |
| "Poz modeli … bulunamadı ya da bozuk" | Bölüm 1'deki indirme komutunu çalıştırın. |
| "Dosya … sınırını aşıyor", "Video çok uzun", "Çözünürlük çok yüksek" | Videoyu kısaltın/küçültün ya da `FA_MAX_UPLOAD_MB`, `FA_MAX_DURATION_S` ile sınırı değiştirin. |
| "Diskte yeterli boş alan yok" | Yer açın ya da eski analizlerin `data/cache` içeriğini silin. |
| "Aynı anda en fazla 20 … analiz" | Bekleyen/seçim bekleyen analizleri tamamlayın veya iptal edin (`FA_MAX_ACTIVE_JOBS`). |
| "Dosya çözümlenebilir bir video değil", "Video kareleri çözülemedi" | Dosya bozuk ya da desteklenmeyen kodekte; başka bir kopyayı deneyin. |
| "Analiz işçisi iş sırasında durdu" | Analizin sayfasında "Analizi yeniden başlat"a basın. İlk çalışmasında yarım kalan iş bu hatayı vermez; uygulama yeniden açılınca yaklaşık 30 sn sonra kendiliğinden kuyruğa döner. |
