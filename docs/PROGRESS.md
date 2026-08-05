# Progress

Son güncelleme: 2026-08-05

## Durum Özeti

Planlama tamamlandı. Üretim kodu henüz yazılmadı.

## Tamamlanan Aşamalar

- [x] Ürün spec analizi (`docs/PRODUCT_SPEC.md`)
- [x] Teknik mimari tasarımı (`docs/ARCHITECTURE.md`)
- [x] ADR'lar yazıldı (`docs/adr/`)
- [x] MVP issue'ları belirlendi (`docs/TASKS.md`)

## Aktif Görevler

- ISS-008 — implementasyon ve otomatik testler tamamlandı; bağımsız review ve human verification bekliyor.

## Issue Durumu

| Issue | Başlık | Durum | Bloke Eden |
|---|---|---|---|
| ISS-001 | Proje iskelet + Docker Compose | `[x]` tamamlandı | — |
| ISS-002 | DB şeması + migrations | `[x]` tamamlandı | ISS-001 |
| ISS-003 | Kimlik doğrulama | `[x]` tamamlandı | ISS-002 |
| ISS-004 | Davet yönetimi | `[-]` kapsam dışı | — |
| ISS-005 | Kanal yönetimi (Admin) | `[x]` tamamlandı | ISS-003 |
| ISS-006 | Takip ürünü yönetimi | `[x]` tamamlandı | ISS-003 |
| ISS-007 | Telegram hesap bağlama | `[x]` tamamlandı | ISS-003 |
| ISS-008 | Telethon listener servisi | `[~]` review bekliyor | ISS-001, ISS-005 |
| ISS-009 | Eşleştirme motoru | `[ ]` bekliyor | ISS-006, ISS-008 |
| ISS-010 | Telegram bildirim servisi | `[ ]` bekliyor | ISS-009 |
| ISS-011 | Duplicate bildirim engelleme | `[ ]` bekliyor | ISS-008, ISS-009 |
| ISS-012 | Eşleşme geçmişi | `[ ]` bekliyor | ISS-009 |
| ISS-013 | Eşleşme test ekranı | `[-]` kapsam dışı | — |
| ISS-014 | Admin paneli | `[-]` kapsam dışı | — |
| ISS-015 | Frontend iskelet + auth UI | `[ ]` bekliyor | ISS-001 |
| ISS-016 | Health check + loglama | `[-]` ertelendi | — |

## Son güncelleme: 2026-08-05 — ISS-008 otomatik doğrulama tamamlandı (listener 51/51 test geçti)

## Öneri: İlk Sprint Kapsamı

Paralel geliştirilebilecek iki iş kolu:

**Kol A (altyapı + backend core):**
1. ISS-001 → ISS-002 → ISS-003 → ISS-016

**Kol B (frontend):**
1. ISS-015 (ISS-001 bitmesini bekler, ISS-003 API'si hazır olunca auth entegrasyonu)

## Bilinen Kısıtlar

- Telethon session ilk kurulumu manuel yapılır; otomatikleştirilemez (OTP gerektirir).
- Kural değişikliklerinin listener'a yansıması 5 dakika sürer (ADR-006).
- Tek Telethon session — session bozulursa tüm bildirimler kesilir.

## Bekleyen Kararlar

- [ ] UI component kütüphanesi seçimi (Tailwind + shadcn/ui önerilir, ISS-015 öncesi netleştirilmeli).
- [ ] Listener ile bot handler ayrı süreç mi yoksa aynı süreçte mi çalışacak (ISS-007 öncesi netleştirilmeli).
- [ ] Eşleşme test ekranı (ISS-013): `matcher.py` backend ile mi, yoksa listener ile mi paylaşılacak; shared `core/` modülü önerilir.
- [ ] Include listesi boşsa eşleşme gerçekleşsin mi? (ISS-009'da iş kuralı netleştirilmeli)

## Sonraki Adım

ISS-008: Bağımsız review ve gerçek Telegram/SIGTERM human verification yapmak.
