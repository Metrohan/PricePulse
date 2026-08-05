# ADR-006: Eşleştirme mantığının listener servisinde çalıştırılması

**Date:** 2026-08-04
**Status:** accepted

## Context

Yeni bir Telegram gönderisi geldiğinde, eşleştirme kuralları nerede değerlendirilecek? Seçenekler: (a) listener servisinde, (b) ayrı bir worker'da, (c) FastAPI endpoint'i aracılığıyla.

## Decision

Listener servisi, PostgreSQL'den tüm aktif kuralları belleğe alır (başlangıçta + her 5 dakikada bir yeniler). Yeni bir mesaj geldiğinde, normalleştirilmiş metni tüm kurallarla karşılaştırır. Eşleşen kullanıcılar için `matches` tablosuna kayıt yazar ve bot üzerinden bildirim tetikler.

Kural yenileme aralığı ortam değişkeni ile ayarlanabilir (`RULE_REFRESH_INTERVAL_SECONDS`, varsayılan 300).

## Alternatives

**FastAPI endpoint'i üzerinden tetikleme:** Listener her mesaj için HTTP isteği gönderir. Ağ atlama ekler, başarısızlık durumunda retry mantığı gerekir. Reddedildi.

**Ayrı worker + mesaj kuyruğu:** En ölçeklenebilir ancak MVP için gereksiz karmaşıklık. ADR-001'de belirtildiği gibi gelecekte bu mimariye geçiş mümkün. Reddedildi.

**Her mesajda DB'den kural sorgulama:** Mesaj hacmi yükseldikçe DB'ye aşırı yük. Bellek içi önbellekle önlenir. Reddedildi.

## Consequences

Pozitif:
- Ek servis yok; iki servis (API + listener) yeterli.
- DB'ye yazma tek yönlü; listener okur ve matches yazar.
- Kural güncellemeleri en fazla 5 dakika içinde aktif olur (kullanıcıya belgelenecek).

Negatif:
- Kural değişiklikleri anlık yansımaz (5 dakika gecikme).
- Çok fazla kullanıcı/kural durumunda bellek baskısı artabilir (MVP ölçeğinde sorun değil).
- Listener yeniden başlatılırsa kural yenileme anında tetiklenir.

## Follow-up

- Listener başlangıcında kural yükleme başarısız olursa servis başlamamalı.
- `RULE_REFRESH_INTERVAL_SECONDS` `.env.example`'a eklenecek.
- Kural güncelleme gecikmesi kullanıcı arayüzünde belgelenecek.
