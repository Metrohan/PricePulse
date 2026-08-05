# Review Report

## Independent re-review outcome — 2026-08-05

Status: **APPROVED** as part of ISS-017. The cache/match transaction boundary,
session documentation, partial-start cleanup, and process-level SIGTERM coverage
were verified. The final repository review returned **READY** with no remaining
BLOCKER, CRITICAL, or MAJOR finding. Real Telegram credential verification remains
manual.

## Remediation response — 2026-08-05

ISS-017 implementation addresses the findings below: cache claim and Match writes now share one transaction, duplicate events retry pending notifications, `.env.example` matches the file-session runtime, partial startup disconnects both clients, and a subprocess test delivers real SIGTERM. Independent re-review is still required; this response is not reviewer approval.

## Review status

`changes_requested`

## Summary

ISS-008'in routing, refresh ve cleanup seam'leri okunabilir ve odak testlerle kapsanmış. Ancak mevcut birleşik listener akışında bir CRITICAL veri bütünlüğü riski ve üç MAJOR lifecycle/operasyon kanıtı sorunu var. Bu bulgular giderilmeden ISS-008 tamamlanmış veya sonraki listener görevleri için güvenli temel kabul edilmemeli.

Bu review implementasyon yazarı tarafından istek üzerine yapılmıştır; repository rol ayrımı gereği bağımsız final onay yerine `changes_requested` kanıtı sağlar.

## Findings

### CRITICAL — Erken `post_cache` commit'i geçici downstream hatasını kalıcı mesaj kaybına dönüştürüyor

**Location:** `listener/message_handler.py:51`, `listener/message_handler.py:72`, `listener/message_handler.py:79`, `listener/main.py:67`

**Evidence:** `store_to_cache()` satırı hemen commit ediyor. Ardından `run_matcher()` veya sonraki işlem hata verirse `_process_event()` geniş `Exception` bloğunda hatayı yalnızca loglayıp event'i tamamlıyor. Aynı Telegram mesajı tekrar işlendiğinde unique constraint nedeniyle `store_to_cache()` `False` döndürüyor ve handler satır 73-75'te matcher'a ulaşmadan çıkıyor.

**Problem:** `post_cache` gerçekte "tamamlandı" işareti gibi kullanılıyor, fakat tamamlanmadan commit ediliyor.

**Consequence:** Geçici DB/matcher hatasında eşleşme ve bildirim kalıcı olarak kaybolabilir. Process ayakta kaldığı için dışarıdan yalnızca log ile fark edilir.

**Recommendation:** `post_cache` ve match persistence'ı tek transaction sınırına alın veya cache kaydına açık processing/completed state ekleyin. Hata halinde rollback/retry mümkün olmalı. Notification ayrı retry edilebilir outbox/state üzerinden yürümeli; broad catch mesajı başarıyla işlenmiş gibi sonlandırmamalı. Bu davranış için "cache insert sonrası matcher hata verir, yeniden deneme downstream işlemi çalıştırır" regresyon testi ekleyin.

### MAJOR — Belgelenen session-string yapılandırması listener tarafından hiç kullanılmıyor

**Location:** `.env.example:31`, `.env.example:35`, `listener/config.py:43`, `listener/main.py:134`

**Evidence:** `.env.example` kullanıcıya `TELEGRAM_SESSION_STRING` üretip saklamasını söylüyor. `load_config()` bu değişkeni okumuyor; yalnızca belgelenmemiş `SESSION_PATH` kullanılıyor ve `TelegramClient` dosya path'i ile kuruluyor.

**Problem:** Operasyon sözleşmesi ile runtime sözleşmesi farklı. Hazırlanan session string tamamen yok sayılıyor.

**Consequence:** Unattended container geçerli session olmadan interaktif login/OTP akışına girebilir veya başlatılamaz; ISS-008'in gerçek Telethon client başlangıcı doğrulanamaz.

**Recommendation:** Tek bir desteklenen yöntem seçin ve kod, `.env.example`, ADR ve operasyon dokümanını eşitleyin. StringSession destekleniyorsa `StringSession(TELEGRAM_SESSION_STRING)` kullanın; dosya session destekleniyorsa provisioning komutu ve `SESSION_PATH` açıkça belgelenip doğrulansın. Eksik/boş credential için startup'ta hızlı ve açıklayıcı validation ekleyin.

### MAJOR — İkinci client başlangıç hatasında ilk client için garantili cleanup yok

**Location:** `listener/main.py:157`, `listener/main.py:158`, `listener/main.py:159`, `listener/main.py:171`

**Evidence:** `user_client.start()` başarılı olduktan sonra `bot_client.start()` hata verirse kontrol `_run_until_shutdown()` fonksiyonuna hiç ulaşmıyor. Disconnect çağrıları yalnızca bu helper'ın `finally` bloğunda.

**Problem:** Client kaynaklarının garantili release yolu iki client da başarıyla başladıktan sonra kuruluyor.

**Consequence:** Startup'ın kısmi başarısında user client düzgün disconnect edilmeden process exception ile çıkıyor; session flush/lock ve kontrollü shutdown garantisi kayboluyor.

**Recommendation:** Client oluşturma/start/wait akışını dış bir `try/finally` ile sarın ve yalnızca gerçekten başlatılan client'ları cleanup edin. `bot_client.start()` hata verdiğinde `user_client.disconnect()` çağrıldığını kanıtlayan test ekleyin.

### MAJOR — SIGTERM kabul kriteri otomatik kanıttan daha güçlü işaretlenmiş

**Location:** `listener/tests/test_main.py:108`, `tasks/active/ISS-008/TASK.md:15`, `tasks/active/ISS-008/TESTS.md:54`

**Evidence:** Test doğrudan önceden set edilmiş bir `asyncio.Event` veriyor; `_handle_signal`, `signal.signal` kaydı veya çalışan container'a gerçek SIGTERM yolu test edilmiyor. Buna karşın TASK kriteri ve `docs/TASKS.md` maddesi tamamlandı olarak işaretli, TESTS belgesindeki manuel SIGTERM doğrulaması ise hâlâ boş.

**Problem:** Helper cleanup testi ile process-level SIGTERM kanıtı aynı şey olarak raporlanmış.

**Consequence:** Kapanış kabul kriteri gerçek runtime'da doğrulanmadan tamamlanmış görünüyor.

**Recommendation:** En azından `_handle_signal` → shutdown event → cleanup zincirini unit/integration düzeyinde test edin; tercihen credentials gerektirmeyen fake-client process harness'ına SIGTERM gönderin. Manual doğrulama tamamlanana kadar ilgili kabul kriterini `[~]`/pending olarak tutun.

## Positive observations

- Aktif kanal filtresi handler çağrısından önce uygulanıyor ve bilinmeyen kanal testi mevcut.
- Her event bağımsız SQLAlchemy session context'i kullanıyor; session kapanışı `get_session` ile garanti altında.
- Refresh hatasında son başarılı mapping korunuyor ve test ediliyor.
- `_run_until_shutdown` yönettiği task'ları gather ederek pending-task sızıntısını önlüyor.
- Duplicate engeli PostgreSQL unique constraint ve `ON CONFLICT DO NOTHING` ile süreçler arası idempotent.
- Statik kalite taraması listener dizini için ortalama 93.3/A bildirdi; hardcoded secret veya kritik güvenlik paterni tespit edilmedi.

## Test review

- Coverage: Listener suite 51/51 geçmiş; yeni `test_main.py` routing, unknown channel, FloodWait sleep, general error containment, refresh success/failure ve helper cleanup'ı kapsıyor.
- Missing scenarios: Partial startup failure cleanup, real signal registration/delivery, downstream failure sonrası retry/recovery, session configuration selection/validation.
- Mock limitations: Telethon reconnect, gerçek FloodWait ve OTP/session sağlığı kanıtlanmıyor.
- Evidence mismatch: Helper-level graceful shutdown testi process-level SIGTERM doğrulaması olarak raporlanmış.

## Security review

`completed`

- Kodda yeni hardcoded credential veya secret loglama tespit edilmedi.
- Session credential sözleşmesi tutarsız; bu doğrudan secret exposure değil, operasyonel availability bulgusudur.

## Performance review

`completed`

- ISS-008 değişikliği yeni unbounded collection/queue eklemiyor.
- Senkron SQLAlchemy çağrıları event loop üzerinde çalışıyor; görevde bilinen risk olarak kaydedilmiş, mevcut MVP kapsamı için ayrı iyileştirme konusu olabilir.

## Remaining uncertainties

- Gerçek Telegram session provisioning ve reconnect davranışı doğrulanmadı.
- Process-level SIGTERM human verification yapılmadı.
- Repository unborn branch ve tamamen untracked olduğu için commit tabanlı diff/PR analizi yapılamadı; review mevcut dosya snapshot'ı üzerinden yapıldı.

## Merge recommendation

`fix_before_merge`
