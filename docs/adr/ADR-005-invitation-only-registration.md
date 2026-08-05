# ADR-005: Davet tabanlı kullanıcı kaydı

**Date:** 2026-08-04
**Status:** accepted

## Context

Ürün spec'inde herkese açık kayıt olmayacağı belirtilmiş. Kullanıcı ekleme mekanizmasının admin kontrolünde olması gerekiyor.

## Decision

- Admin, web panelinden tek kullanımlık davet token'ı (UUID v4) üretir.
- Token 7 gün geçerli; süresi dolmuş veya kullanılmış token geçersiz.
- Davet URL'si: `https://<domain>/register?token=<UUID>`
- Davet sahibi URL'yi açar, kullanıcı adı/e-posta/şifre girer ve kaydı tamamlar.
- Kayıt sonrası token `used_at` ile işaretlenir.
- Davet, `role` alanı içerebilir (member/admin); belirtilmezse varsayılan `member`.

## Alternatives

**Admin tüm kullanıcıları manuel oluşturup şifre belirlesin:** Ergonomik değil; ilk giriş şifre değişimi akışı gerektirir. Reddedildi.

**E-posta onaylı kayıt:** E-posta servis entegrasyonu gerektirir; MVP'yi karmaşıklaştırır. Reddedildi.

## Consequences

Pozitif:
- Tam admin kontrolü.
- E-posta servis bağımlılığı yok.
- Token tek kullanımlık olduğu için davet linkinin yanlış kişiye ulaşma riski sınırlı.

Negatif:
- Davet linki başkasına iletilirse kullanılabilir (7 gün penceresi).
- Admin her yeni kullanıcı için aksiyon almak zorunda.

## Follow-up

- `invitations` tablosu: `id, token, role, created_by, expires_at, used_by, used_at`.
- Süresi dolmuş davetleri listeleyen admin ekranı.
- Davet token'ı URL'den alındığında kayıt formu önceden dolu gelirse UX iyileşir.
