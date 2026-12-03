# ADR-001: Telethon listener'ı ayrı bir Docker servisi olarak çalıştırma

**Date:** 2026-08-04
**Status:** accepted

## Context

Sistemin, seçili Telegram kanallarını sürekli dinlemesi gerekiyor. Bu görev uzun ömürlü bir asyncio event loop gerektirir ve FastAPI'nin request-response döngüsüyle doğal olarak çakışır. İki seçenek değerlendirildi: (a) FastAPI içinde `asyncio` background task olarak çalıştırma, (b) ayrı bir Docker servisi olarak çalıştırma.

## Decision

Listener, PostgreSQL veritabanını paylaşan ayrı bir Docker Compose servisi (`listener`) olarak çalışacak. İki servis arasında mesaj kuyruğu veya HTTP API olmayacak; listener doğrudan veritabanına yazacak.

## Alternatives

**FastAPI background task:** Daha az kaynak tüketir ancak API servisi restart edildiğinde listener da yeniden başlar. Listener çökmesi API'yi etkileyebilir. Ayrı bir Python process değil, aynı süreçte çalıştığı için izolasyon zayıftır.

**Mesaj kuyruğu (Redis/RabbitMQ) aracılığıyla ayrıştırma:** En sağlam çözüm ancak MVP için gereksiz karmaşıklık ekler. Ayrı servis kararıyla gelecekte kuyruğa geçiş kapısı açık kalır.

## Consequences

Pozitif:
- Listener ve API bağımsız olarak restart edilebilir.
- Listener çökmesi API'yi etkilemez.
- Her servis kendi log akışına sahiptir.
- Gelecekte mesaj kuyruğuna taşıma kolaylaşır.

Negatif:
- İki servis ayrı izlenmelidir.
- Shared-nothing yerine shared-DB pattern: listener DB şemasına bağımlıdır.
- DB üzerinden aşırı polling riski; kural yenileme aralığı (ADR-006) ile yönetilir.

## Follow-up

- ADR-006: Listener'ın kuralları ne sıklıkla yenileyeceğini belirle.
- Listener'ın sağlık durumu `listener_status` tablosu veya heartbeat endpoint ile raporlanmalı.
