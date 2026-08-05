# Telegram Deal Tracker — Product Specification

## Amaç

Birden fazla kullanıcının, ortak Telegram indirim kanallarından yalnızca ilgilendikleri ürünlere ait gönderileri almasını sağlayan web tabanlı sistem.

Kullanıcılar takip etmek istedikleri ürünleri web panelinden yönetir. Sistem, seçili Telegram kanallarındaki yeni gönderileri takip eder. Bir gönderi kullanıcının takip kurallarıyla eşleşirse gönderinin görseli, açıklaması ve Telegram bağlantısı kullanıcıya Telegram botu üzerinden gönderilir.

## Temel Kullanıcı Akışı

1. Kullanıcı davet bağlantısıyla sisteme kayıt olur.
2. Web paneline giriş yapar.
3. Telegram hesabını web panelinden bağlar.
4. Takip etmek istediği ürünü ekler.
5. Ürün için dahil edilecek, zorunlu ve hariç tutulacak ifadeleri belirler.
6. Ortak Telegram listener yeni kanal gönderilerini takip eder.
7. Gönderi kullanıcı kurallarıyla eşleşirse Telegram bildirimi gönderilir.
8. Kullanıcı eşleşme geçmişini web panelinden görüntüler.

## Roller

### Admin

- Kullanıcı davet edebilir.
- Kullanıcıları aktif veya pasif yapabilir.
- Takip edilen Telegram kanallarını yönetebilir.
- Listener ve sistem durumunu görüntüleyebilir.
- Sistem genelindeki istatistikleri görebilir.

### Member

- Kendi takip ürünlerini yönetebilir.
- Telegram hesabını bağlayabilir.
- Kendi eşleşme geçmişini görebilir.
- Kendi bildirim ayarlarını değiştirebilir.

## MVP Kapsamı

- Çok kullanıcılı web uygulaması
- Admin ve member rolleri
- Davet tabanlı kullanıcı kaydı
- Kullanıcı adı/e-posta ve şifreyle giriş
- Kullanıcıya özel takip ürünleri
- Include, required ve exclude ifadeleri
- Ortak Telegram kanal havuzu
- Tek Telethon user session
- Web üzerinden Telegram bot hesabı bağlama
- Telegram üzerinden kullanıcıya bildirim gönderme
- Fotoğraf, caption ve kaynak gönderi bağlantısı
- Eşleşme geçmişi
- Duplicate bildirim engelleme
- Eşleşme test ekranı
- Admin kanal ve kullanıcı yönetimi
- Health check ve temel loglama

## MVP Dışı

- Ürünün gerçekten indirime girip girmediğini doğrulama
- Harici mağazalardan fiyat çekme
- OCR
- Görsel analizi
- Yapay zekâ veya embedding tabanlı eşleştirme
- Her kullanıcı için ayrı Telethon session
- Her kullanıcının kendi Telegram kanallarını eklemesi
- Herkese açık kayıt
- Mobil uygulama
- E-posta bildirimi
- Web push bildirimi
- Gelişmiş fiyat geçmişi

## Eşleştirme Kuralları

Bir gönderinin bir takip ürünüyle eşleşmesi için:

1. Include ifadelerinden en az biri bulunmalıdır.
2. Required ifadelerinin tamamı bulunmalıdır.
3. Exclude ifadelerinden hiçbiri bulunmamalıdır.

Karşılaştırma öncesinde metin normalize edilmelidir:

- Küçük harfe çevirme
- Unicode normalizasyonu
- Türkçe karakter normalizasyonu
- Noktalama işaretlerini temizleme
- Fazla boşlukları kaldırma
- `16GB`, `16 GB`, `16G` benzeri formatları mümkün olduğunca ortaklaştırma

## Bildirim İçeriği

Bildirim şunları içermelidir:

- Telegram gönderisinin görseli
- Orijinal caption
- Eşleşen takip ürününün adı
- Kaynak kanal
- Eşleşen ifade
- Orijinal Telegram gönderisinin bağlantısı

## Ana Teknik Kararlar

- Frontend: React + Vite + TypeScript
- Backend: FastAPI
- ORM: SQLAlchemy 2
- Migration: Alembic
- Database: PostgreSQL
- Telegram listener: Telethon
- Bildirim: Telegram Bot API
- Authentication: kısa ömürlü access token + refresh token
- Deployment: Docker Compose
- Reverse proxy: Nginx
