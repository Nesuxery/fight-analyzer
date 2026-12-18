# Değerlendirme raporu

> **AI tahmini — resmi sonuç değildir.** Uygulamanın hakem motoru, resmi sonuç ve resmi istatistiklerle karşılaştırıldı. Bu dosyayı `python -m fight_analyzer.eval` üretir; elle düzenlemeyin.

Kural seti abc_2025 · motor v4 · özellikler v1 · ağırlıklar abc_2025_v1 · seed 2025 (300 örnek) · değerlendirme v1

**2 maç, 0 doğrulanmış.** Aralıklar Wilson %95. Az örnekten ya da az maçtan çıkan değerler "gösterge" olarak işaretli: doğruluk iddiası değildir.

> Doğrulanmamış veri içeriyor (`verified: false`): resmi sayılar kaynağında kontrol edilmeden bu rapordaki sonuçlar yayımlanmaz, ayar ve README tablosu yalnızca doğrulanmış maçları kullanır.

## Maçlar

| Maç | Profil | Resmi sonuç | AI (bitiş bilinmiyorken) | Analiz | Düzeltme | Doğrulandı |
| --- | --- | --- | --- | --- | --- | --- |
| UFC 242: Khabib Nurmagomedov – Dustin Poirier (2019-09-07) | bitiş, grappling ağırlıklı | Khabib Nurmagomedov · Submission, R3 2:06 | kazanan belirsiz · bitiş (yöntem belirsiz), R3 2:06 | f7bcc043 | 0 | hayır |
| UFC 298: Alexander Volkanovski – Ilia Topuria (2024-02-17) | bitiş, vuruş ağırlıklı | Ilia Topuria · KO/TKO, R2 3:32 | Ilia Topuria · bitiş KO/TKO, R2 3:32 | 80b67cce | 0 | hayır |

## Algılama (10 dövüşçü-raunt)

Her satır, dövüşçü-raunt başına tespit edilen ile resmi sayı. "Beklenen pay": motorun puanlarken kullandığı isabet (olma × isabet × sahiplik olasılığı toplamı).

| Ölçüm | n | Tespit | Resmi | Ort. mutlak hata | Ort. sapma | Pearson | Spearman |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Önemli isabet (sayılan) | 10 · gösterge | 8 | 116 | 10,8 | -10,8 | 0,78 | 0,69 |
| Önemli isabet (beklenen pay) | 10 · gösterge | 25,6 | 116 | 9,12 | -9,04 | 0,93 | 0,89 |
| Önemli deneme | 10 · gösterge | 195 | 264 | 9,7 | -6,9 | 0,9 | 0,91 |
| Kontrol, yer üstü (sn) | 10 · gösterge | 0 | 535 | 53,5 | -53,5 | — | — |
| Kontrol, yer üstü + klinç (sn) | 10 · gösterge | 4,2 | 535 | 53,69 | -53,08 | -0,27 | -0,08 |

| Olay | Resmi | Tespit | Eşleşen | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| Knockdown (özellik sayımı, olasılar dahil) | 1 | 1 | 1 | 1/1 · %100 (%95: %21–%100) · gösterge | 1/1 · %100 (%95: %21–%100) · gösterge |
| Knockdown (motor için önemli hasar) | 1 | 0 | 0 | — (0) | 0/1 · %0 (%95: %0–%79) · gösterge |
| Takedown | 7 | 0 | 0 | — (0) | 0/7 · %0 (%95: %0–%35) · gösterge |
| Takedown denemesi | 8 | 1 | 0 | 0/1 · %0 (%95: %0–%79) · gösterge | 0/8 · %0 (%95: %0–%32) · gösterge |
| Submission denemesi | 3 | 0 | 0 | — (0) | 0/3 · %0 (%95: %0–%56) · gösterge |

## Puanlama (1 resmi kartlı raunt)

Raunt kazananı kesintiden önceki skorlarla: resmi hakem çoğunluğu ile AI hakem çoğunluğu. Resmi 10-8: hakemlerin çoğunluğu 10-8 ya da daha geniş.

| Ölçüm | Değer |
| --- | --- |
| Raunt kazananı uyumu | 1/1 · %100 (%95: %21–%100) · gösterge |
| Raunt kazananı uyumu, "Ölçülemedi" olmayanlar | 1/1 · %100 (%95: %21–%100) · gösterge |
| AI'nın "Ölçülemedi" dediği rauntlar | 0/1 · %0 (%95: %0–%79) · gösterge |
| Hakem kartı düzeyinde uyum | 3/3 · %100 (%95: %44–%100) · gösterge |
| Skor uyumu (ör. 10-9) | 1/1 · %100 (%95: %21–%100) · gösterge |
| 10-8 precision | — (0) |
| 10-8 recall | — (0) |

## Maç sonucu (2 maç)

Motor bitişi bilmeden çalıştırıldı (uygulamada onay verilmeden önceki gibi): bitiş önerisi ya da kararı kendisi buldu mu?

| Ölçüm | Değer |
| --- | --- |
| Kazanan | 1/2 · %50 (%95: %9–%91) · gösterge |
| Yöntem grubu | 1/2 · %50 (%95: %9–%91) · gösterge |
| Bitiş raundu | 2/2 · %100 (%95: %34–%100) · gösterge |
| Bitiş anı, ortalama hata (maç süresi) | 0 sn (n = 2) · gösterge |
| Karar türü | — (0) |
| Kararda kartların kazananı (resmi bitişle) | — (0) |

## Güvenilirlik (1 raunt)

AI'nın raunt kazananına verdiği olasılık, güven düzeylerinin sınırlarıyla kutulara ayrıldı; her kutuda gerçekleşen doğruluk. Kutular olasılığa göredir: uygulama "Yüksek" düzeyi henüz göstermediği için (en fazla "Orta") o kutudaki rauntlar ekranda daha düşük düzeyle görünür.

| Düzey | Olasılık | Raunt | Ortalama olasılık | Doğruluk |
| --- | --- | --- | --- | --- |
| Çok yakın | %0–%60 | 0 | — | — (0) |
| Düşük | %60–%75 | 0 | — | — (0) |
| Orta | %75–%90 | 0 | — | — (0) |
| Yüksek | %90–%100 | 1 | %94 | 1/1 · %100 (%95: %21–%100) · gösterge |

Brier skoru: resmi çoğunluğa karşı 0,004, hakem oy payına karşı 0,004 · gösterge.

## Görülmeyen vuruş hacmi

`unseen.base_catch` şu an 0,27. Bu veriyle ima edilen değer (beklenen isabet / resmi isabet / görünürlük tahmini; resmi isabeti en az birkaç olan dövüşçü-rauntların medyanı): 0,38 (n = 7 · gösterge). Yalnızca güveni etkiler; kendiliğinden değiştirilmez.

## Medya skorları (resmi değil)

Ayara ve README doğruluk tablosuna girmez; resmi kartı olmayan rauntlarda yön gösterir.

AI raunt kazananı = medya puanlayıcılarının çoğunluğu: 1/2 · %50 (%95: %9–%91) · gösterge.

## UFC 242: Khabib Nurmagomedov – Dustin Poirier

Kırmızı: Khabib Nurmagomedov · Mavi: Dustin Poirier · analiz f7bcc043

| R | Resmi kartlar | Resmi | AI kartları (A, B, C) | AI | P (AI'nın kazananı) | Düzey | Medya |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | yok | — | 9-10, 9-10, 9-10 (Ölçülemedi) | Mavi | %59 | Çok yakın | Jay Pettry: 10-8; Ben Duffy: 10-8; Brian Knapp: 10-9 |
| R2 | yok | — | 10-9, 10-9, 10-9 (Ölçülemedi) | Kırmızı | %60 | Düşük | Jay Pettry: 10-9; Ben Duffy: 10-9; Brian Knapp: 10-9 |
| R3 | durduruldu | — | 10-9, 10-9, 10-9 (Ölçülemedi) | Kırmızı | %81 | Düşük | — |

| R | Köşe | Önemli isabet: resmi / tespit / beklenen | Önemli deneme: resmi / tespit | KD | TD | Kontrol: resmi / tespit (yer + klinç) | Submission den. | Kapsam |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | Kırmızı | 8 / 0 / 0,9 | 12 / 9 | 0 / 0 | 3 / 0 | 3:39 / 0:00 (0:00) | 1 / 0 | %97 |
| R1 | Mavi | 2 / 0 / 1 | 6 / 12 | 0 / 0 | 0 / 0 | 0:00 / 0:00 (0:00) | 0 / 0 | %97 |
| R2 | Kırmızı | 13 / 1 / 2,7 | 26 / 21 | 0 / 0 | 3 / 0 | 3:42 / 0:00 (0:00) | 0 / 0 | %97 |
| R2 | Mavi | 8 / 0 / 1,7 | 28 / 15 | 0 / 0 | 0 / 0 | 0:00 / 0:00 (0:00) | 0 / 0 | %97 |
| R3 | Kırmızı | 1 / 1 / 1,4 | 3 / 11 | 0 / 0 | 1 / 0 | 1:31 / 0:00 (0:00) | 1 / 0 | %101 |
| R3 | Mavi | 2 / 0 / 0,4 | 5 / 4 | 0 / 0 | 0 / 0 | 0:00 / 0:00 (0:00) | 1 / 0 | %101 |

- Doğrulanmamış veri (verified: false): resmi kaynakla karşılaştırılmadı.

## UFC 298: Alexander Volkanovski – Ilia Topuria

Kırmızı: Alexander Volkanovski · Mavi: Ilia Topuria · analiz 80b67cce

| R | Resmi kartlar | Resmi | AI kartları (A, B, C) | AI | P (AI'nın kazananı) | Düzey | Medya |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | 10-9, 10-9, 10-9 | Kırmızı | 10-9, 10-9, 10-9 | Kırmızı | %94 | Orta | — |
| R2 | durduruldu | — | 9-10, 9-10, 9-10 | Mavi | %52 | Çok yakın | — |

| R | Köşe | Önemli isabet: resmi / tespit / beklenen | Önemli deneme: resmi / tespit | KD | TD | Kontrol: resmi / tespit (yer + klinç) | Submission den. | Kapsam |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | Kırmızı | 26 / 2 / 5,9 | 52 / 45 | 0 / 0 | 0 / 0 | 0:00 / 0:00 (0:03) | 0 / 0 | %100 |
| R1 | Mavi | 15 / 1 / 3 | 38 / 21 | 0 / 0 | 0 / 0 | 0:00 / 0:00 (0:00) | 0 / 0 | %100 |
| R2 | Kırmızı | 21 / 1 / 5,3 | 55 / 34 | 0 / 0 | 0 / 0 | 0:00 / 0:00 (0:00) | 0 / 0 | %100 |
| R2 | Mavi | 20 / 2 / 3,2 | 39 / 23 | 1 / 1 | 0 / 0 | 0:03 / 0:00 (0:01) | 0 / 0 | %100 |

- Doğrulanmamış veri (verified: false): resmi kaynakla karşılaştırılmadı.
