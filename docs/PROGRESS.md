# Progress

Son güncelleme: 2026-08-05

## Durum özeti

Kapsam içi MVP davranışları uygulanmış durumda. `docs/FULL_TASK_REVIEW.md` düzeltmeleri ISS-017 altında tamamlandı ve bağımsız review **READY** sonucu verdi; gerçek Telegram human verification bekleniyor.

## Doğrulanan sonuçlar

- Backend: 103 test geçti (31 + 72 olarak iki grupta).
- Listener: 63 test geçti.
- Frontend: ESLint, TypeScript, 4 Vitest testi ve production build geçti.
- Backend/listener ruff ve mypy geçti.
- Alembic drift yok; Docker Compose config geçerli.

## Issue durumu

| Issue | Durum |
|---|---|
| ISS-001–ISS-003 | Uygulandı |
| ISS-004 | Kapsam dışı; `just seed` replacement hazır |
| ISS-005–ISS-012 | Uygulandı; bağımsız review tamamlandı |
| ISS-013–ISS-014 | Kapsam dışı |
| ISS-015 | Uygulandı; gerçek frontend test/lint gate hazır |
| ISS-016 | Ertelendi |
| ISS-017 | Otomatik doğrulama ve bağımsız review tamamlandı; human verification bekliyor |

## Bilinen sınırlar

- Gerçek Telegram kanal/bot teslimatı geçerli credential ve session ile insan doğrulaması gerektirir.
- Telegram send ile DB acknowledgement arasında global transaction yoktur; dar crash penceresi at-least-once teslimat üretebilir.
- Backend toplu pytest ortam süresine yaklaştığı için dosya grupları halinde doğrulandı.
- `python-jose` timezone-naive `utcnow()` deprecation warning üretir.
- Production npm ağacında high/critical açık yok; React Router için major-v7 geçişi gerektiren iki moderate advisory takip edilmelidir.

## Sonraki kesin adım

Geçerli credential ile `tasks/active/ISS-017/TESTS.md` içindeki gerçek Telegram human verification adımlarını tamamla.
