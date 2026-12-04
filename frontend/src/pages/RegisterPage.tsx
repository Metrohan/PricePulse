import { FormEvent, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { authApi } from '../api/auth'
import { ApiError } from '../api/client'
import styles from './LoginPage.module.css'

export default function RegisterPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const [inviteToken, setInviteToken] = useState(searchParams.get('token') ?? '')
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await authApi.register({
        invite_token: inviteToken.trim(),
        email: email.trim(),
        username: username.trim(),
        password,
      })
      navigate('/login', { replace: true })
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Kayıt başarısız. Davet linkini ve alanları kontrol edin.'
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className={styles.wrapper}>
      <form onSubmit={handleSubmit} className={styles.card}>
        <h1 className={styles.title}>PricePulse — Kayıt Ol</h1>

        {error && <p className={styles.error}>{error}</p>}

        <label className={styles.label}>
          Davet kodu
          <input
            className={styles.input}
            type="text"
            value={inviteToken}
            onChange={e => setInviteToken(e.target.value)}
            required
          />
        </label>

        <label className={styles.label}>
          E-posta
          <input
            className={styles.input}
            type="email"
            value={email}
            onChange={e => setEmail(e.target.value)}
            required
          />
        </label>

        <label className={styles.label}>
          Kullanıcı adı
          <input
            className={styles.input}
            type="text"
            value={username}
            onChange={e => setUsername(e.target.value)}
            minLength={3}
            required
          />
        </label>

        <label className={styles.label}>
          Şifre (en az 8 karakter)
          <input
            className={styles.input}
            type="password"
            value={password}
            onChange={e => setPassword(e.target.value)}
            minLength={8}
            required
          />
        </label>

        <button className={styles.btn} type="submit" disabled={submitting}>
          {submitting ? 'Kaydediliyor…' : 'Kayıt Ol'}
        </button>

        <p style={{ marginTop: '0.75rem', fontSize: '0.85rem', textAlign: 'center' }}>
          Zaten hesabın var mı? <Link to="/login">Giriş Yap</Link>
        </p>
      </form>
    </div>
  )
}
