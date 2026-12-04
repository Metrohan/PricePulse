import { useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { authApi } from '../api/auth'
import { meApi, LinkTokenResponse } from '../api/me'
import styles from './MePage.module.css'

export default function MePage() {
  const { user } = useAuth()
  const [linkData, setLinkData] = useState<LinkTokenResponse | null>(null)
  const [linking, setLinking] = useState(false)
  const [unlinking, setUnlinking] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [unlinked, setUnlinked] = useState(false)

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [changingPw, setChangingPw] = useState(false)
  const [pwMessage, setPwMessage] = useState<string | null>(null)
  const [pwError, setPwError] = useState<string | null>(null)

  async function handleChangePassword(e: React.FormEvent) {
    e.preventDefault()
    setChangingPw(true); setPwError(null); setPwMessage(null)
    try {
      await authApi.changePassword(currentPassword, newPassword)
      setCurrentPassword(''); setNewPassword('')
      setPwMessage('Şifreniz güncellendi.')
    } catch {
      setPwError('Şifre değiştirilemedi. Mevcut şifrenizi ve yeni şifrenin en az 8 karakter olduğunu kontrol edin.')
    } finally {
      setChangingPw(false)
    }
  }

  async function handleGenerateLink() {
    setLinking(true); setError(null)
    try {
      const data = await meApi.createLinkToken()
      setLinkData(data)
    } catch {
      setError('Bağlantı linki oluşturulamadı.')
    } finally {
      setLinking(false)
    }
  }

  async function handleUnlink() {
    if (!confirm('Telegram hesabını ayırmak istediğinize emin misiniz?')) return
    setUnlinking(true); setError(null)
    try {
      await meApi.unlinkTelegram()
      setUnlinked(true)
      setLinkData(null)
    } catch {
      setError('Bağlantı kesilemedi.')
    } finally {
      setUnlinking(false)
    }
  }

  const isLinked = !unlinked && !!user?.telegram_chat_id

  return (
    <div className={styles.wrapper}>
      <h2 className={styles.heading}>Hesabım</h2>

      <div className={styles.card}>
        <div className={styles.row}>
          <span className={styles.label}>Kullanıcı adı</span>
          <span>{user?.username}</span>
        </div>
        <div className={styles.row}>
          <span className={styles.label}>E-posta</span>
          <span>{user?.email}</span>
        </div>
        <div className={styles.row}>
          <span className={styles.label}>Rol</span>
          <span className={styles.role}>{user?.role === 'admin' ? 'Admin' : 'Üye'}</span>
        </div>
      </div>

      <div className={styles.section}>
        <h3 className={styles.subheading}>Telegram Bildirimleri</h3>

        {error && <p className={styles.error}>{error}</p>}

        {isLinked ? (
          <div className={styles.linked}>
            <p className={styles.linkedMsg}>✓ Telegram hesabınız bağlı. Eşleşmeler bildirim olarak gönderilecek.</p>
            <button className={styles.btnDanger} onClick={handleUnlink} disabled={unlinking}>
              {unlinking ? 'Ayrılıyor…' : 'Bağlantıyı Kes'}
            </button>
          </div>
        ) : (
          <div>
            <p className={styles.hint}>
              Telegram üzerinden bildirim alabilmek için hesabınızı bota bağlamanız gerekiyor.
            </p>
            <button className={styles.btnPrimary} onClick={handleGenerateLink} disabled={linking}>
              {linking ? '…' : 'Bağlantı Linki Oluştur'}
            </button>
            {linkData && (
              <div className={styles.linkBox}>
                <p className={styles.linkInstructions}>
                  Aşağıdaki butona tıklayın ve Telegram'da botumuzla konuşmayı başlatın:
                </p>
                <a
                  href={linkData.deep_link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={styles.deepLink}
                >
                  Telegram'da Aç →
                </a>
                <p className={styles.expiry}>
                  Link geçerlilik süresi: {new Date(linkData.expires_at).toLocaleTimeString('tr-TR')}
                </p>
              </div>
            )}
          </div>
        )}
      </div>

      <div className={styles.section}>
        <h3 className={styles.subheading}>Şifre Değiştir</h3>
        {pwError && <p className={styles.error}>{pwError}</p>}
        {pwMessage && <p className={styles.linkedMsg}>✓ {pwMessage}</p>}
        <form onSubmit={handleChangePassword} style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem', maxWidth: '340px' }}>
          <input
            type="password"
            placeholder="Mevcut şifre"
            value={currentPassword}
            onChange={e => setCurrentPassword(e.target.value)}
            required
            style={{ padding: '0.5rem 0.75rem', borderRadius: '6px', border: '1px solid #cbd5e1' }}
          />
          <input
            type="password"
            placeholder="Yeni şifre (en az 8 karakter)"
            value={newPassword}
            onChange={e => setNewPassword(e.target.value)}
            minLength={8}
            required
            style={{ padding: '0.5rem 0.75rem', borderRadius: '6px', border: '1px solid #cbd5e1' }}
          />
          <button className={styles.btnPrimary} type="submit" disabled={changingPw}>
            {changingPw ? 'Güncelleniyor…' : 'Şifreyi Güncelle'}
          </button>
        </form>
      </div>
    </div>
  )
}
