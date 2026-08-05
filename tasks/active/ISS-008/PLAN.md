# Plan

## Current behavior

- `listener/main.py` user ve bot Telethon client'larını aynı event loop içinde başlatıyor.
- Aktif kanallar başlangıçta yükleniyor ve `_refresh_loop` ile varsayılan 300 saniyede yenileniyor.
- `NewMessage` handler yalnızca `active_channels` eşlemesinde bulunan chat kimliklerini `handle_new_message` fonksiyonuna aktarıyor.
- `listener/message_handler.py` mesaj metninin SHA-256 hash'ini `post_cache` tablosuna PostgreSQL `ON CONFLICT DO NOTHING` ile yazıyor.
- SIGTERM/SIGINT global shutdown event'ini set ediyor; ana coroutine bekleyen task'ları iptal edip iki client'ı disconnect ediyor.
- Mevcut testler kanal sorgusu ile `post_cache` insert/dedup davranışını kapsıyor; event routing, refresh yaşam döngüsü ve shutdown orchestration test edilmiyor.

## Verified root cause

ISS-008 üretim kodunun büyük bölümü daha önce yazılmış, ancak `tasks/active/ISS-008/` oluşturulmamış ve kabul kriterleri testlerle tamamlanmamış. Bu nedenle görev durumu ile repository davranışı birbirinden kopmuş ve üç ana kabul kriterinden yalnızca DB dedup davranışı doğrudan kanıtlanmış durumda.

## Proposed behavior

- Mevcut küçük mimari korunacak ve dış bağımlılıklar enjekte edilebilir/test edilebilir seam'lere ayrılacak.
- Event routing aktif kanal kontrolünü, DB session yaşam döngüsünü ve hata izolasyonunu doğrulayan testlerle kapsanacak.
- Refresh loop ilk yüklemeyi gereksiz tekrar etmeden, mapping'i okuyucular için tutarlı şekilde değiştirecek ve shutdown event'iyle gecikmeden duracak.
- Client task'larından biri beklenmedik biçimde tamamlanırsa süreç kontrollü cleanup yoluna girecek; SIGTERM/SIGINT aynı cleanup yolunu kullanacak.
- FloodWait ve genel handler hatalarının listener ana döngüsünü düşürmediği test edilecek.

## Alternatives considered

- Ayrı worker/queue eklemek: ADR-001 ve MVP kapsamına aykırı, reddedildi.
- Async SQLAlchemy'ye geçmek: event-loop bloklama riskini azaltır ancak ISS-008 için gereksiz geniş refactor, ertelendi.
- Backend modellerini listener'a doğrudan import etmek: image sınırlarını ve packaging'i değiştirir; bu görevde mevcut minimal mirror yaklaşımı korunacak.
- Gerçek Telegram hesabıyla otomatik E2E: OTP/session sırrı gerektirdiğinden CI testi olamaz; human verification olarak bırakılacak.

## Affected files

| File | Reason |
|---|---|
| `listener/main.py` | Event routing, refresh ve client lifecycle davranışını test edilebilir ve güvenli hale getirmek |
| `listener/channel_loader.py` | Gerekirse mapping yenileme kontratını netleştirmek |
| `listener/message_handler.py` | Handler transaction/error kontratını korumak ve test kapsamını tamamlamak |
| `listener/tests/test_main.py` | Routing, refresh, FloodWait ve shutdown testleri |
| `listener/tests/test_message_handler.py` | Async entry point ve duplicate erken dönüş testi |
| `listener/tests/test_channel_loader.py` | Aktif/inaktif kanal yenileme regresyonları |
| `tasks/active/ISS-008/*` | Durable durum, test ve review kanıtı |
| `docs/PROGRESS.md` | Görev tamamlandığında güncel proje durumu |
| `docs/TASKS.md` | Görev tamamlandığında acceptance işaretleri |

## Risks

- Telethon decorator ve client lifecycle mock'ları gerçek kütüphane davranışından sapabilir; saf yardımcı seam'ler üzerinden test edilmeli.
- Task iptal sırası client disconnect çağrılarını atlamamalı; cleanup `finally` benzeri garantili bir yol kullanmalı.
- Shared mutable channel mapping yenilenirken handler kısmi state görmemeli; mapping tek assignment/snapshot yaklaşımıyla korunmalı veya kısa, senkron bir replace uygulanmalı.
- DB hatasından sonra aynı session kullanılmamalı; her event bağımsız session açmaya devam etmeli.

## Test matrix

| Scenario | Expected result | Level |
|---|---|---|
| Aktif kanal mesajı | Doğru DB channel UUID ile handler bir kez çağrılır | Unit |
| Bilinmeyen/inaktif kanal mesajı | Handler çağrılmaz | Unit |
| Handler `FloodWaitError` üretir | Bekleme uygulanır, process düşmez | Unit |
| Handler genel hata üretir | Hata loglanır, process düşmez | Unit |
| Kanal refresh başarılı | Eski mapping tamamen yeni snapshot ile değiştirilir | Unit |
| Kanal refresh DB hatası | Son başarılı mapping korunur | Unit |
| Duplicate mesaj insert | İkinci insert `False`, satır sayısı bir | PostgreSQL integration |
| SIGTERM/shutdown event | Task'lar iptal edilir, iki client disconnect edilir | Async unit |
| Listener test paketi | Tüm listener testleri geçer | Integration |
| Repository checks | Mevcut lint/typecheck/test komutları regressionsız geçer veya baseline sınırlaması kaydedilir | Repository |

## Implementation order

1. Mevcut listener testlerini çalıştırıp baseline sonucu kaydet.
2. `main.py` içindeki event handling ve lifecycle akışını küçük test edilebilir fonksiyonlara ayır; davranışı değiştirmeden cleanup garantisini güçlendir.
3. Routing, refresh, hata izolasyonu ve shutdown testlerini ekle.
4. Listener test paketini ve uygun repository kontrollerini çalıştır.
5. Bağımsız reviewer rolüyle kabul kriterleri ve diff incelemesi yap; BLOCKER/CRITICAL bulguları gider.
6. `STATE.yaml`, `HANDOFF.md`, `TESTS.md`, `REVIEW.md`, `docs/PROGRESS.md` ve `docs/TASKS.md` kayıtlarını kanıtlarla güncelle.

## Verified facts

- `post_cache(channel_id, telegram_message_id)` unique constraint migration ve iki modelde mevcut.
- `store_to_cache` named constraint üzerinden `ON CONFLICT DO NOTHING` kullanıyor.
- Compose listener servisi DB healthcheck'ini bekliyor ve Telethon session path'i için volume bağlıyor.
- Listener image'ında Telethon 1.36.0, SQLAlchemy 2.0.35 ve pytest-asyncio 0.24.0 pinli.
- Git repository `main` branch'inde henüz commit yok ve tüm çalışma ağacı untracked; worktree oluşturmak güvenli değil.

## Assumptions

- `listener/main.py` ve ilgili testlerdeki mevcut kod korunması gereken önceki insan/agent çalışmasıdır.
- ISS-007 bot handler aynı process içinde kalacaktır; bu görev yalnızca mevcut entegrasyonunu regressionsız korur.
- Gerçek Telegram hesabıyla doğrulama human verification aşamasında yapılacaktır.

## Open questions

- Plan insan kontrolü ve onayı bekliyor.
