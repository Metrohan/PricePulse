# ADR-003: Türkçe metin normalleştirme stratejisi

**Date:** 2026-08-04
**Status:** accepted

## Context

Telegram gönderileri Türkçe içerik barındırır. Eşleştirme kuralları keyword tabanlıdır. "iPhone 16 GB", "iPhone 16gb", "iphone 16 GB" gibi varyasyonların aynı kuralla eşleşmesi gerekiyor. OCR ve AI tabanlı çözümler MVP dışında.

## Decision

Saf Python ile deterministik normalleştirme pipeline'ı:

1. `unicodedata.normalize("NFKC", text)` — unicode formunu ortaklaştır.
2. Türkçe-ASCII karakter dönüşümü: `ğ→g, ş→s, ı→i, ö→o, ü→u, ç→c` (büyük harfler de).
3. `.lower()` — küçük harfe çevir.
4. Birim ayrıştırması: `(\d+)\s*(gb|tb|mb|mp|mah|hz|ghz|mm|cm|inch|")` → `\1\2` (boşluk kaldır, birim küçük harf).
5. Noktalama temizleme: alfanümerik ve boşluk dışındaki karakterleri sil.
6. `re.sub(r"\s+", " ", text).strip()` — fazla boşluk kaldır.

Normalleştirme hem gönderi metnine hem de kural ifadelerine uygulanır. Kural ifadeleri kayıt sırasında normalize edilerek DB'de saklanır.

## Alternatives

**Fuzzy matching (rapidfuzz/fuzzywuzzy):** Yanlış pozitif riski yüksek; "iPhone" "iPad" ile eşleşebilir. Kullanıcı kontrolünü azaltır. Reddedildi.

**NLP token matching (spaCy):** MVP için aşırı; Türkçe model ağır. Reddedildi.

**Embedding tabanlı semantik eşleştirme:** Ürün spec'inde açıkça MVP dışı olarak belirtilmiş. Reddedildi.

## Consequences

Pozitif:
- Tamamen deterministik; aynı girdi her zaman aynı çıktıyı üretir.
- Harici bağımlılık yok.
- Test edilmesi kolay; birim testleri yeterli.
- Kural ifadeleri DB'de normalize saklandığından karşılaştırma basit string `in` operasyonu.

Negatif:
- Yanlış yazım (typo) yakalamaz.
- Semantik varyasyonları yakalamaz ("laptop" ↔ "dizüstü").
- Kural ifadelerinin kullanıcı tarafından normalize farkındalığıyla girilmesi önerilmeli.

## Follow-up

- Normalleştirme fonksiyonunu `backend/app/core/normalizer.py` olarak izole et.
- Eşleşme test ekranı (ISS-013) bu modülü doğrudan çağırmalı.
- Kural kayıt endpoint'i normalize değeri yanıt olarak döndürmeli (kullanıcı görsün).
