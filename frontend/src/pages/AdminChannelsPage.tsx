import { useEffect, useState } from 'react'
import { channelsApi, Channel } from '../api/channels'
import styles from './AdminChannelsPage.module.css'

export default function AdminChannelsPage() {
  const [channels, setChannels] = useState<Channel[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [name, setName] = useState('')
  const [channelId, setChannelId] = useState('')
  const [username, setUsername] = useState('')
  const [creating, setCreating] = useState(false)

  useEffect(() => {
    channelsApi.list()
      .then(setChannels)
      .catch(() => setError('Kanallar yüklenemedi.'))
      .finally(() => setLoading(false))
  }, [])

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault()
    const id = parseInt(channelId)
    if (!name.trim() || isNaN(id)) return
    setCreating(true)
    setError(null)
    try {
      const ch = await channelsApi.create({
        telegram_channel_id: id,
        name: name.trim(),
        ...(username.trim() ? { username: username.trim() } : {}),
      })
      setChannels(prev => [ch, ...prev])
      setName(''); setChannelId(''); setUsername('')
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Oluşturulamadı.')
    } finally {
      setCreating(false)
    }
  }

  async function handleToggle(ch: Channel) {
    try {
      const updated = await channelsApi.update(ch.id, { is_active: !ch.is_active })
      setChannels(prev => prev.map(x => x.id === ch.id ? updated : x))
    } catch {
      setError('Güncelleme başarısız.')
    }
  }

  async function handleDelete(id: string) {
    if (!confirm('Bu kanalı silmek istediğinize emin misiniz?')) return
    try {
      await channelsApi.delete(id)
      setChannels(prev => prev.filter(x => x.id !== id))
    } catch {
      setError('Silinemedi.')
    }
  }

  return (
    <div>
      <h2 className={styles.heading}>Kanal Yönetimi</h2>

      <form onSubmit={handleCreate} className={styles.form}>
        <input className={styles.input} placeholder="Kanal adı" value={name} onChange={e => setName(e.target.value)} required />
        <input className={styles.input} placeholder="Telegram kanal ID (-100…)" value={channelId} onChange={e => setChannelId(e.target.value)} required />
        <input className={styles.input} placeholder="@username (isteğe bağlı)" value={username} onChange={e => setUsername(e.target.value)} />
        <button className={styles.btnPrimary} type="submit" disabled={creating}>
          {creating ? '…' : 'Ekle'}
        </button>
      </form>

      {error && <p className={styles.error}>{error}</p>}

      {loading ? (
        <p className={styles.muted}>Yükleniyor…</p>
      ) : channels.length === 0 ? (
        <p className={styles.muted}>Henüz kanal eklenmemiş.</p>
      ) : (
        <ul className={styles.list}>
          {channels.map(ch => (
            <li key={ch.id} className={styles.item}>
              <span className={`${styles.dot} ${ch.is_active ? styles.dotActive : styles.dotInactive}`} />
              <div className={styles.info}>
                <span className={styles.name}>{ch.name}</span>
                <span className={styles.meta}>{ch.telegram_channel_id}{ch.username ? ` · @${ch.username}` : ''}</span>
              </div>
              <div className={styles.actions}>
                <button className={styles.btnSmall} onClick={() => handleToggle(ch)}>
                  {ch.is_active ? 'Pasif' : 'Aktif'}
                </button>
                <button className={`${styles.btnSmall} ${styles.btnDanger}`} onClick={() => handleDelete(ch.id)}>
                  Sil
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
