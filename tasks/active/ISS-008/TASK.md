# ISS-008: Telethon listener servisi

## Problem

Listener servisi iskeleti ve bazı ISS-008 parçaları mevcut olsa da aktif kanal mesajlarının uçtan uca yönlendirilmesi, kanal listesinin periyodik yenilenmesi ve SIGTERM ile temiz kapanma davranışı durable görev kaydı ve yeterli test kanıtı olmadan bırakılmıştır.

## Goal

Tek bir Telethon user session ile aktif kanalları dinleyen, yeni mesajları idempotent biçimde `post_cache` tablosuna yazan, kanal listesini yenileyen ve SIGTERM aldığında temiz kapanan test edilebilir listener altyapısını tamamlamak.

## Acceptance criteria

- [x] Aktif bir kanaldan gelen mesaj `post_cache` tablosuna yazılır; aktif olmayan veya bilinmeyen kanal mesajı işlenmez.
- [x] Aynı kanal ve Telegram mesaj kimliği ikinci kez işlendiğinde `ON CONFLICT DO NOTHING` ile atlanır.
- [x] Aktif kanal eşlemesi başlangıçta yüklenir ve yapılandırılmış aralıkta atomik olarak yenilenir.
- [x] SIGTERM/SIGINT kapanışı bekleyen task'ları sonlandırır ve hem user hem bot client bağlantısını kapatır.
- [x] Geçici handler/yenileme hataları loglanır ve listener döngüsünü düşürmez.
- [x] Listener testleri gerçek Telegram bağlantısı gerektirmeden kabul davranışlarını kanıtlar.

## In scope

- Telethon user client başlangıcı ve `NewMessage` yönlendirmesi.
- Aktif kanalların DB'den başlangıçta ve periyodik yüklenmesi.
- `post_cache` idempotent insert davranışı.
- Listener task yaşam döngüsü ve graceful shutdown.
- ISS-008 davranışlarına yönelik unit/integration testleri.
- İlgili görev ve durum belgeleri.

## Out of scope

- Mesajları ürün kurallarıyla eşleştirmek (ISS-009).
- Telegram bildirimi göndermek (ISS-010).
- Kullanıcı başına ayrı Telethon session.
- Production deployment veya gerçek Telegram hesabıyla OTP/session oluşturma.
- Backend/listener model sahipliğini genel bir shared-package refactor'ına dönüştürmek.

## Constraints

- Tek paylaşımlı Telethon user session kullanılmalı (ADR-004).
- Listener ayrı Docker servisi olarak kalmalı (ADR-001).
- Duplicate engeli DB unique constraint ve PostgreSQL `ON CONFLICT DO NOTHING` ile sağlanmalı.
- Gerçek Telegram kimlik bilgileri testlere veya repoya yazılmamalı.
- Mevcut ISS-007 bot handler davranışı korunmalı.

## Known risks

- Telethon session bozulması tüm kanal dinlemeyi durdurur.
- Senkron SQLAlchemy işlemleri event loop'u kısa süreli bloke edebilir; bu görevde mimari genişletme yapılmayacaktır.
- Listener modelleri backend şemasını elle aynaladığı için şema drift riski vardır.
- Gerçek Telegram reconnect/flood-wait davranışı yalnızca mock testlerle tam kanıtlanamaz.

## Human verification

1. Test hesabının izlediği aktif kanala benzersiz bir mesaj gönderin.
2. Mesajın `post_cache` tablosuna tek satır olarak yazıldığını doğrulayın.
3. Listener container'ına SIGTERM gönderip loglarda iki client'ın temiz kapandığını ve sürecin kontrollü çıktığını doğrulayın.
