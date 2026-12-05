# Fight Analyzer v2

## Hedef

Fight Analyzer kayıtlı MMA videolarını tamamen yerelde analiz eder. v2 hedefi: roundları ABC kurallarına göre puanlayan bir hakem motoru, kayıt bitince kazananı açıklayan bir karar ekranı ve aydınlık, minimalist bir arayüz.

## Puanlama ilkeleri

- Referans metin: ABC "MMA Bout Scoring — Judging Criteria Clarification" (Temmuz 2025, Ağustos 2025'te onaylandı). 2017 metnindeki "önce saldırganlık, sonra alan kontrolü" sırası ve "üç kriterden ikisi varsa 10-8" kuralı artık geçerli değil.
- Skoru deterministik bir kural motoru üretir. Aynı girdi ve aynı seed her zaman aynı sonucu verir.
- Gerekçe metinleri şablondan üretilir. Metin katmanı skoru asla değiştirmez.
- Yalnızca ofansif eylemlerin sonucu puanlanır; savunma puanlanmaz. Round kazananı yalnızca deneme veya aktivite sayısıyla belirlenmez.
- Her türetilmiş metrik bir güven değeri (0–1) taşır. Düşük güvenli veri arayüzde öyle gösterilir, kesinmiş gibi sunulmaz.
- Kesin tespit edilemeyen bir olay gerçekmiş gibi kaydedilmez; `unknown` ya da "belirsiz" olarak işaretlenir. Eksik görüntü, kamera açısı, örtüşme veya düşük görüntü kalitesi güveni düşürüyorsa nedeniyle birlikte gösterilir.
- Bitişler (KO, TKO, submission, diskalifiye, hakem durdurması) puan kararıyla karıştırılmaz; onaylı bitiş kartlardan önce gelir.
- Mevcut momentum sistemi korunur. Puanlamaya girmez; kazanma olasılığı ya da hakem puanı gibi gösterilmez.
- Kullanıcı düzeltmeleri (olay, sahiplik, round sınırı, puan kesintisi, bitiş) ham tespitten ayrı saklanır ve puanlamayı yeniden tetikler.
- Kural seti sürümlüdür (`abc_2025`). Komisyona göre değişen eşikler ve tüm ağırlıklar koda gömülmez, config'ten okunur.
- Sonuç arayüzün her yerinde "AI tahmini" olarak etiketlenir; resmi sonuç değildir.

## Çalışma düzeni

- v2 görevlerinde önce ilgili kodu oku, mevcut yapıyı kısaca özetle ve bir uygulama planı çıkar. Onayımı almadan kod yazma.
- Mevcut özellikleri bozma: yükleme, iş kuyruğu, seçim, overlay oynatıcı, zaman çizelgesi, olay listesi, dışlanan bölümler, MP4/CSV/JSON dışa aktarma, geçmiş analizler, Demo modu.
- Veri sözleşmeleri Pydantic modellerinde tanımlanır. JSON Schema ve TypeScript tipleri mevcut üretim akışıyla yeniden üretilir; elle TS tipi yazma.
- Analiz şeması değişirse sürümünü artır. Eski analizler açılabilir kalsın; gerekiyorsa "Bu analiz eski sürümle yapıldı — yeniden işle" uyarısı göster.
- Ağır işler (OCR, tespit, özellik çıkarımı) worker'da çalışır. Puanlama motoru, önbellekteki round özelliklerinden bir saniyenin altında hesaplanabildiği sürece API'de istek anında çalışabilir. Sonuç girdilerine göre (özellik sürümü, düzeltmeler, ağırlık sürümü, seed) önbelleğe alınır. Yeni bağımlılıklar CPU'da ve çevrimdışı çalışmalı; eklemeden önce gerekçesini yaz.
- Kod tanımlayıcıları İngilizce. Arayüz metinleri Türkçe ve tek bir metin dosyasında toplanır. `<html lang="tr">` korunur, böylece büyük harfte İ ve I doğru çıkar.
- Yeni arayüz iki temada da kontrol edilir ve yalnızca anlamsal tokenlar kullanır. Skor kartı PNG/PDF dışa aktarımı her zaman açık temada üretilir.
- Kod okuma, araştırma ve bağımsız inceleme için ek ajan (alt ajan ya da iş akışı) açılabilir. Ajanların bulgusu doğrulanmadan kabul edilmez; denetimler (testler, `check.cmd`, arayüz kontrolü) yine yapılır.
- Bitirmeden önce pytest, node --test ve oxlint çalıştır. Hepsi geçmeden "bitti" deme.
- Teslim raporu: değişen dosyalar, nasıl test edildiği, bilinen sınırlamalar, açık sorular.

## Terimler

| Arayüz (TR) | Kod (EN) |
| --- | --- |
| Kırmızı köşe / Mavi köşe | red / blue corner |
| Hasar · Baskınlık · Süre | damage · dominance · duration |
| Başarılı vuruş / grappling | successful striking / grappling |
| Saldırganlık · Alan kontrolü | aggressiveness · fighting area control |
| Önemli vuruş · Yere düşürme | significant strike · knockdown |
| Kontrol süresi · Aktif kontrol | control time · active control |
| Submission denemesi · Ters çevirme | submission attempt · reversal |
| Puan kesintisi | point deduction |
| Oybirliği · Bölünmüş · Oy çokluğu kararı | unanimous · split · majority decision |
| Teknik karar · Sonuçsuz · Diskalifiye | technical decision · no contest · disqualification |
| Raunt (R1, R2…) | round |

## Mevcut kodla bağlantı

- Öncelik: Bu dosya NOTES.md (oradaki "Değişmeyen kurallar" dahil), README.md ya da docs/KULLANIM.md ile çelişirse bu dosya geçerlidir; ör. Aşama 9'daki katı kriter sırası artık geçerli değil. Çelişmeyen "Değişmeyen kurallar" aynen geçerlidir. O belgeler ilgili v2 bölümü uygulanırken güncellenir.
- Köşeler: `FighterId.fighter_a` kırmızı, `fighter_b` mavi köşedir; bu eşleme sabittir (`backend/fight_analyzer/jobs/store.py` → `_fighters`, `backend/fight_analyzer/export/frames.py` → `FIGHTER`). Kimin hangi köşede olduğu, seçim çapalarındaki `red_detection_id` / `blue_detection_id` ile `names.red` / `names.blue` alanlarından okunur. "Tarafları değiştir" (`POST /jobs/{id}/swap`) bu alanları takas edip kimlik, olay ve momentum sonuçlarını yeniden üretir; eşlemeyi değiştirmez. Kişiye ait kullanıcı girdileri (kazanan, kesinti, sahiplik düzeltmesi) taraf değiştirilince kişiyle birlikte taşınır. Takas `backend/fight_analyzer/jobs/store.py` → `swap_corners` içinde `swap_fighter_ids` ile yapılır; olay düzeltmeleri (`corrections` tablosu) aynı işlemde `corrections.swapped` ile takas edilir. Kişiye ait yeni bir girdi eklenince oraya da eklenir. Kimlik değerleri eski analizlerde ve önbelleklerde kayıtlı olduğu için yeniden adlandırılmaz; köşeye göre adlandırılan yeni alanlar `red` / `blue` kullanır.
- Tema: Açık · Koyu · Sistem (`frontend/src/app/theme.ts`, ilk boyamadan önce `frontend/index.html` içindeki betik). Renk rolleri `frontend/src/styles/tokens.css` başındaki yorumda: beyaz yazılı dolgu (`--red`, `--blue`, `--warning-fill`…), sayfadaki yazı ve işaret (`--red-fg`, `--blue-fg`, `--warning`…), koyu yüzeydeki işaret (`--red-on-ink`, `--blue-on-ink`), nötr dolgu (`--primary` / `--on-primary`). Video sahnesi ve overlay renkleri iki temada aynıdır.
- Arayüz metinleri: `frontend/src/labels.ts`. Yeni ya da değişen metin oraya yazılır; bileşenlerdeki mevcut metinler o bileşene dokunuldukça taşınır.
- Raunt: Arayüzde TDK yazımı "Raunt" kullanılır; çekimli halleri raundu, raunda, raundun (ünsüzle başlayan eklerde t kalır: rauntlar, rauntta). R1, R2 kısaltmaları aynı kalır, kodda `round`. docs/v2-plan.md'deki arayüz metinlerinde geçen "round" da arayüzde "raunt" yazılır. Mevcut "Raund" yazıları ekranlar yenilenirken değişir.
- Puanlama yeri: Hakem motoru (Bölüm 4) API'de, `GET /jobs/{id}/judging` isteğinde çalışır: `backend/fight_analyzer/judging/engine.py` → `judge(Case, ağırlıklar, ayarlar)` → `JudgingResult`. `Case` tek yerde kurulur: `judging/analysis.py` → `judge_analysis` (etkin analiz `features.prepare`, `Job.rounds` ve raunt özellikleri, `Job.bout`, kullanıcının bitişi ve kesintileri, raunt başına izleme kalitesi); API, dışa aktarma (JSON'daki `judging`) ve `python -m fight_analyzer.judging <iş>` onu kullanır. Canlı raunt kartı (Bölüm 5) `GET /jobs/{id}/judging/live?frame=N` → `judging/live.py` → `live_round`: raunt o karede kesilir (`prepare` kesilmiş pencereyle, `features.known_by` ile yalnızca o kareye kadar biten olaylar ve hasar sinyalleri), `engine.judge_round` ile "yarım" puanlanır; raundun son karesinde `GET /judging`'in o raundu birebirdir (test: `tests/test_judging_live.py`). Kartın kalan süresi tarayıcıda (`frontend/src/model/roundClock.ts`). Geçmiş listesi yalnızca sonucu alır: `GET /jobs/{id}/judging/outcome` (aynı önbellekli sonuç). Raunt başına veri kalitesi rozeti (İyi / Orta / Düşük ve nedenleri) motorda: `judging/data_quality.py`, eşikler ağırlık dosyasının `data_quality` bloğunda; puana girmez. "Sonucu gizle" (Bölüm 5.3) tarayıcıda tek yerde: `frontend/src/model/reveal.ts` (raundun kartı son karesi gösterilince, sonucun tamamı onaylı durdurmanın raunt sonunda ya da videonun sonunda açılır; tercih ve izlenen en ileri kare analiz başına `localStorage`'da, `hooks/useReveal.ts`). Sonuç gösteren yeni bir yüzey (sekme, liste satırı, önizleme, başlık, dışa aktarma önizlemesi) bu geçitten geçer. Sonuç bellekte önbelleğe alınır; anahtarda olay ve düzeltme anahtarı, `FEATURES_VERSION`, `ENGINE_VERSION`, rauntlar, maç biçimi, bitiş, kesintiler, dışlanan bölümler, izleme anahtarı, ağırlık dosyası (sürüm, seed, değerler) ve ayarlar var; bir maç 60–150 ms. Ağırlıklar ve eşikler `judging/weights/abc_2025_v1.json`'da (`config.JudgingSettings.weights_file`). Motor mantığı değişince `ENGINE_VERSION`'ı artır. Raunt özellikleri (Bölüm 3c) `backend/fight_analyzer/features.py` → `prepare` / `report`, `GET /jobs/{id}/features` (raunt başına birkaç ms; kapsamın girdileriyle bellekte önbellek, `FEATURES_VERSION`). Raunt sınırları ve raunt sayısı `Job.rounds` ile `Job.bout`'tan gelir (elle > scorebug saati > raunt arası; birleştirme tek yerde: `backend/fight_analyzer/rounds.py`); dışa aktarma da aynı kurulumu kullanır. Raunt sınırı yoksa her raunt "Puanlanamadı"; tüm video bir raunt sayılmaz.
- Dışlanan bölümler: Etkin liste = kullanıcının bölümleri (`Job.exclusions`) + geri alınmamış otomatik bölümler (`Job.auto_exclusions`); birleştirme tek yerde: `backend/fight_analyzer/nonfight.py` (rauntlardan giriş / raunt arası / maç sonrası; yayın sinyallerinden tekrar ve duraklama: `backend/fight_analyzer/broadcast/replay.py`). İstatistik, kartlar, momentum ve dışa aktarma aynı listeyi `ScoringSummary.exclusions`'tan okur. Listeyi değiştirebilen her API ucu (raunt, maç ayarı, bitiş, elle bölüm dışlama, otomatik bölümü geri alma) `api/routes/jobs.py` → `_refresh_momentum` çağırır; yeni bir uç eklenince o da çağırır. Geri alınanlar `params.dismissed_auto`'da kare aralığı olarak durur; kişiye ait değildir, taraf değiştirmede dokunulmaz.
- Olay düzeltmeleri (Bölüm 3c): ayrı tablo, tespit değişmez. Etkin olay listesi tek yerde: `backend/fight_analyzer/corrections.py` → `apply`, API ve dışa aktarmada `features.prepare` üzerinden. Olayları okuyan her yeni tüketici (sayım, özellik, kart, momentum, dışa aktarma) onu kullanır; düzeltmeyi değiştiren uç `_refresh_momentum` çağırır. Momentum önbellek anahtarına düzeltmelerin özeti girer (`ScoringSummary.corrections_key`).
- Kontroller: `check.cmd` hepsini çalıştırır: pytest, şema ve TS tipi güncelliği, tsc, oxlint, node --test, derleme.
- Sözleşme değişince: `backend` içinde `python -m fight_analyzer.contracts.export`, ardından `frontend` içinde `npm run gen:types`. Şema sürümü: `backend/fight_analyzer/contracts/common.py` → `SCHEMA_VERSION`. Şema dosyası ana sürümle adlanır (`shared/schemas/fight-analyzer.v2.schema.json`); ana sürüm artınca önceki dosya "eski sürüm" olarak işaretlenip olduğu gibi kalır (o sürümle dışa aktarılmış dosyalar için), yeniden üretilmez. Şema sürümü değişince `python -m tests.support.frame_fixture` ve `quality_fixture` da çalışır (ikisi `schema_version` taşır).
- Önbellek sürümleri: Kimlik, kamera, olay, momentum ya da yayın (scorebug saati, raunt tespiti) mantığı değişince ilgili sabiti artır (`IDENTITY_VERSION`, `CAMERA_VERSION`, `EVENTS_VERSION`, `MOMENTUM_VERSION`, `BROADCAST_VERSION`); yoksa eski sonuçlar önbellekten gelir. Kimlik ayarları `TrackingSettings`'e eklenmez: oradaki her alan takip hazırlığı anahtarına girer ve ~12 dk'lık hazırlığı yeniden çalıştırır; yeri `IdentitySettings`'tir (yalnızca kimlik anahtarına girer). `KEY_SCHEMA = "1.2.0"` sabit kalır; değişirse saatler süren poz çıkarımı baştan yapılır. Kare istatistiği formülü değişince `backend` içinde `python -m tests.support.frame_fixture`, veri kalitesi özeti değişince `python -m tests.support.quality_fixture` çalıştır.
- Zaman kapsamı ve veri kalitesi: "İstatistikler" ve "Veri kalitesi" sekmelerinin kapsamı (Tüm maç · Raunt · Oynatma anına kadar) tek yerde kareye çevrilir: `frontend/src/model/scope.ts` → `scopeRange`; yeni bir metrik grubu aralığı oradan alır. Veri kalitesi özeti arka uçta `backend/fight_analyzer/tracking/quality.py` → `summarize`, tarayıcıda `frontend/src/model/quality.ts`; ikisi `shared/fixtures/track-quality.json` ile denetlenir. "Kime ait belirsiz" olaylar (`FightEvent.attribution_uncertain`) momentuma ve dövüşçü sayımlarına (istatistikler, MP4/CSV, `RoundFeatures`, hakem motoru) girmez; ayrı bir "belirsiz" sayısı olarak gösterilir (Bölüm 3c). Puanlamada kimseye sayılmaz, yalnızca güveni etkiler (duyarlılık); kullanıcı sahibini belirleyince sayılır. Raunt bazlı kalite özeti dışa aktarılan JSON'da `judging.rounds[].data_quality` (`track` dahil).
- Planın tamamı: `docs/v2-plan.md`.
