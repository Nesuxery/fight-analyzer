# Ağırlık ayarı (maç bazında dışarıda bırakarak)

> **AI tahmini — resmi sonuç değildir.** Hakem motorunun ağırlıkları resmi hakem kartlarına göre arandı. Bu dosyayı `python -m fight_analyzer.eval tune` üretir; elle düzenlemeyin.

Kural seti abc_2025 · motor v4 · şimdiki ağırlıklar abc_2025_v1 · değerlendirme v1

## Veri

- Aranan maçlar (2): ufc242-nurmagomedov-poirier, ufc298-volkanovski-topuria
- Resmi kartı olan kararla biten: 0 · resmi kazananı olan kartlı raunt: 1 · resmi 10-8: 0

## Arama

- Izgara: w2 / w1 ∈ {0,4, 0,5, 0,6, 0,7}; w3 / w1 ∈ {0,2, 0,3, 0,35, 0,45}; kümülatif ölçek ∈ {0,15, 0,25, 0,35}.
- 48 aday; ağırlık dosyasının kurallarının reddettiği 6 (ör. w2, w3'ün üstünde değil).
- 10-8 eşikleri aranmadı: yeterli resmi 10-8 raunt yok.

## Sonuç

| | Raunt kazananı uyumu |
| --- | --- |
| Şimdiki ağırlıklar, tüm maçlar | 1/1 · %100 (%95: %21–%100) · gösterge |
| En iyi değerler, tüm maçlar (aynı veride) | 1/1 · %100 (%95: %21–%100) · gösterge |
| Dışarıda bırakılan maç: seçilen değerlerle | 1/1 · %100 (%95: %21–%100) · gösterge |
| Dışarıda bırakılan maç: şimdiki ağırlıklarla | 1/1 · %100 (%95: %21–%100) · gösterge |

Kazanç: 0 raunt. 10-8 F1 (dışarıda bırakılan): şimdiki —, seçilen —.

En iyi değerler: w2 / w1 0,6, w3 / w1 0,35, kümülatif ölçek 0,25.

| Dışarıda bırakılan maç | Diğerlerinde seçilen | Raunt | Seçilenle | Şimdikiyle |
| --- | --- | --- | --- | --- |
| ufc242-nurmagomedov-poirier | w2 / w1 0,6, w3 / w1 0,35, kümülatif ölçek 0,25 | 0 | 0 | 0 |
| ufc298-volkanovski-topuria | w2 / w1 0,6, w3 / w1 0,35, kümülatif ölçek 0,25 | 1 | 1 | 1 |

## Karar

Yeni ağırlık dosyası önerilmedi:

- Resmi kartı olan kararla biten maç 0; en az 6 gerekli.
- Resmi kazananı olan kartlı raunt 1; en az 20 gerekli.
- Dışarıda bırakılan maçlarda kazanç 0 raunt; en az 2 gerekli.
- En iyi değerler şimdiki ağırlıklarla aynı.

## "Yüksek" güven düzeyi

AI'nın raunt kazananına en az %90 olasılık verdiği ve düzeyi başka bir nedenle (ör. "Ölçülemedi", çok yakın) sınırlanmayan rauntlar: 1/1 · %100 (%95: %21–%100) · gösterge. Koşul: en az 15 raunt ve en az %85 doğruluk. Koşul sağlanmıyor: "Yüksek" kapalı kalır.
