# Kalibrasyon veri seti

Hakem motorunun gerçek maçlarda ne kadar doğru olduğunu ölçmek için kullanılan maçlar (v2 Bölüm 6).
Her maç için bir JSON dosyası vardır: resmi sonuç, açıklanmışsa resmi hakem kartları ve raunt bazlı
resmi istatistikler. Sayılar herkese açık kaynaklardan elle girilir; uygulama çevrimdışıdır, bu
verileri internetten çekmez.

| Yol | İçerik |
| --- | --- |
| `fights/<kısa-ad>.json` | maç başına bir dosya |
| `template.json` | boş şablon |
| `schema.json` | dosyaların JSON şeması (üretilir: `python -m fight_analyzer.contracts.export`) |
| `reports/latest.md`, `reports/latest.json` | son değerlendirme raporu (üretilir: `python -m fight_analyzer.eval`) |
| `videos/` | isterseniz videoları burada tutun; repoya girmez |

Videolar, kare görüntüleri ve yerel yollar bu klasördeki dosyalara yazılmaz.

## Maç ekleme

Komutlar `backend` klasöründe çalışır.

1. Videoyu uygulamada analiz edin. Dövüşçüleri seçin, raunt sınırlarını ve maç biçimini kontrol edin.
2. Dosyanın iskeletini analizden çıkarın (uygulamada Resmi sonuç girdiyseniz o da gelir):

   ```bash
   ..\.venv\Scripts\python.exe -m fight_analyzer.eval new --job <analiz-no>
   ```

   Ya da `template.json`'u `fights/<kısa-ad>.json` olarak kopyalayın. `id` dosya adıyla aynı olmalı.
3. Alanları doldurun (aşağıdaki tablo). `?` içeren ve `null` bırakılmış zorunlu alanlar denetimden geçmez.
4. Denetleyin:

   ```bash
   ..\.venv\Scripts\python.exe -m fight_analyzer.eval --fight <kısa-ad> --no-write
   ```

5. Sayıları resmi kaynakta kontrol edince `"verified": true` yapın. Ağırlık ayarı ve README'deki
   doğruluk tablosu yalnızca doğrulanmış maçları kullanır.
6. Raporu yenileyin: `..\.venv\Scripts\python.exe -m fight_analyzer.eval` (`reports/latest.*` yazılır).

## Alanlar

**Zorunlu**

| Alan | İçerik | Örnek |
| --- | --- | --- |
| `id` | dosya adıyla aynı kısa ad | `"ufc298-volkanovski-topuria"` |
| `event`, `date` | etkinlik ve tarih (YYYY-AA-GG) | `"UFC 298"`, `"2024-02-17"` |
| `scheduled_rounds` | planlanan raunt sayısı | `5` |
| `video.filename` | analiz ettiğiniz dosyanın adı (klasör yok) | `"topuria-volkanovski.mp4"` |
| `red`, `blue` | dövüşçü adları | `"Alexander Volkanovski"` |
| `official.method` | `decision`, `ko_tko`, `submission`, `disqualification`, `no_contest`, `accidental_foul` | `"ko_tko"` |
| `official.winner` | `"red"`, `"blue"` ya da `null` (beraberlik, sonuçsuz) | `"blue"` |
| `official.round`, `official.time` | yalnızca erken biten maçta: raunt ve raunt içindeki süre (`"m:ss"`; maçın toplam süresi değil) | `2`, `"3:32"` |
| `official.decision_type` | karar ve teknik kararda: `unanimous`, `split`, `majority`, `unanimous_draw`, `majority_draw`, `split_draw` | `"split"` |
| `stats[]` | her raunt ve iki köşe: `kd`, `sig` ("x of y"), `td` ("x of y"), `ctrl` ("m:ss") | `"26 of 52"`, `"3:39"` |

**İsteğe bağlı ama değerli**

- `official.judges[]`: `{"name": "Sal D'Amato", "red": [10, 10, 9], "blue": [9, 9, 10]}`. Her dizi raunt
  sırasıyla (ilk eleman R1), kartta yayımlandığı gibi. Açıklanmayan raunt yazılmaz (ya da `null`); bitişte
  durdurulan raunt kartlarda yoktur. Kararla biten maçta puanlama ölçümü buna dayanır. Üç kartın toplamı
  karar türünü ve kazananı vermezse denetim "check the order (red first) of the scores" der: skorlar büyük
  olasılıkla ters sırayla yazılmıştır.
- `official.deductions[]`: `{"round": 2, "corner": "blue", "points": 1}`. Kartlar kesinti düşülmüş
  yayımlanır; değerlendirme kesintiyi geri ekler ve rauntu kesintiden önceki skorlarla karşılaştırır.
- `stats[]` içinde `head`, `body`, `leg`, `distance`, `clinch`, `ground`, `total` ("x of y"), `sub_att`,
  `rev`. Verilirse kafa + gövde + bacak ve mesafe + klinç + yer toplamı `sig`'e eşit olmalı.
- `media[]`: resmi kartı olmayan rauntlar için medya skorları, kaynağıyla:
  `{"source": "Sherdog, …", "name": "…", "red": [10], "blue": [8]}`. Raporda ayrı satırda durur; ayara ve
  README doğruluk tablosuna girmez.
- `video.sha256`, `job` (aynı videonun birden çok analizi varsa hangisi), `sources[]` (neyi nereden
  aldığınız, gerçek kaynak adıyla), `notes`, `verified`.

## Kurallar

- Sayıları UFCStats'te göründüğü gibi yazın: `"26 of 52"`, `"3:39"`. Kontrol süresi `--` ise öyle bırakın:
  ölçülmemiş sayılır, 0 değil.
- Köşeler dosyanın içinde tutarlı olsun yeter. Değerlendirme adları uygulamadaki köşelerle eşler
  (büyük/küçük harf, aksan ve İ/ı farkı yok sayılır); uygulamada taraf değiştirdiyseniz de doğru eşler.
- UFCStats yöntemleri: "KO/TKO" ve "TKO - Doctor's Stoppage" → `ko_tko`; "Submission" → `submission`;
  "Decision - Unanimous/Split/Majority" → `decision` ve uygun tür; "DQ" → `disqualification`.
- Kasıtsız faulle erken biten maç: kartlarla karara bağlandıysa (teknik karar) `"method": "accidental_foul"`,
  `decision_type`, `round` ve `time` (kazanan, teknik beraberlikte `null`); sonuçsuz kaldıysa `accidental_foul`,
  `round` ve `time`, kazanan ve tür yok. Teknik kararda yarım kalan raunt da kartlarda puanlanır.
  "Overturned", "Could Not Continue" ya da "Other" görürseniz o gece kafeste çıkan sonucu yazın ve
  durumu `notes`'a ekleyin.
- Kayıtta raundun bir kısmı eksikse resmi sayılar ölçeklenmez; rapor kapsamı ayrıca yazar.

## Kaynaklar

- Raunt istatistikleri: UFCStats, maç ayrıntıları sayfasındaki "Per round" tabloları.
- Hakem kartları: kararlar için MMADecisions; bitişlerde, yayımlandıysa UFC.com "Official Judges Scorecards"
  haberi.
- Medya skorları: MMADecisions'taki medya puanları ya da yayın kuruluşlarının raunt raunt puanları.

Değerlendirme veri klasörüne (`FA_DATA_DIR`, varsayılan `data/`) hiçbir şey yazmaz: iş veritabanının
geçici bir kopyasını okur. Raporlardaki her AI sayısı tahmindir, resmi sonuç değildir.
