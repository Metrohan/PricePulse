# ADR-004: Tek paylaşımlı Telethon user session

**Date:** 2026-08-04
**Status:** accepted

## Context

Telethon, Telegram MTProto user API'sini kullanır. Her kullanıcı hesabı bağımsız session gerektirir. Çok kullanıcılı bir sistemde her kullanıcı için ayrı session yönetmek (farklı telefon, OTP süreci) MVP kapsamını aşıyor.

## Decision

Sistemde tek bir Telethon user session bulunacak. Bu hesap tüm takip edilen kanallara üye olacak ve gönderileri dinleyecek. Session dosyası Docker volume'da saklanacak. Kimlik bilgileri (API_ID, API_HASH, telefon numarası veya session string) environment variable olarak yönetilecek.

İlk oturum açma (OTP süreci) deployment sırasında manuel olarak yapılacak. Oluşan `.session` dosyası volume'a persist edilecek.

## Alternatives

**Her kullanıcı kendi Telethon session'ı ile kanal eklesin:** Ürün spec'inde açıkça MVP dışı olarak belirtilmiş. Her kullanıcının kendi Telegram hesabını listener olarak bağlaması gizlilik riski de taşır. Reddedildi.

**Telegram Bot API ile kanal okuma:** Bot API'si kanal mesajlarını push yerine pull ile alabiliyor. Ancak normal kanal mesajlarını gerçek zamanlı almak için MTProto gerekiyor; Bot API yetersiz kalır. Reddedildi.

## Consequences

Pozitif:
- Oturum yönetimi basit; tek session.
- Kanal ekleme/çıkarma admin tarafından yönetilir; kullanıcıya maruziyet yok.
- Listener kodu tek hesap varsayımıyla basit kalır.

Negatif:
- Session bozulursa tüm sistem dinlemeyi keser.
- Telegram, aynı hesabın çok sayıda kanalı çok hızlı takip etmesini flood-limit ile kısıtlayabilir.
- Session yenileme (süresi dolma) operasyonel dikkat gerektirir.

## Follow-up

- Session sağlığını izleyen heartbeat mekanizması ekle.
- Session yenileme prosedürü `docs/OPERATIONS.md`'ye belgelenecek.
- Kanal sayısı büyüdükçe Telegram rate limit izlenmeli.
