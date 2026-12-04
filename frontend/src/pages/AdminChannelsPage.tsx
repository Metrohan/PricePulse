import { useEffect, useState } from 'react'
import { channelsApi, Channel } from '../api/channels'
import { invitationsApi, Invitation } from '../api/invitations'
import styles from './AdminChannelsPage.module.css'

export default function AdminChannelsPage() {
  const [channels, setChannels] = useState<Channel[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [name, setName] = useState('')
  const [channelId, setChannelId] = useState('')
  const [username, setUsername] = useState('')
  const [creating, setCreating] = useState(false)

  const [invitations, setInvitations] = useState<Invitation[]>([])
  const [inviteRole, setInviteRole] = useState<'member' | 'admin'>('member')
  const [creatingInvite, setCreatingInvite] = useState(false)
  const [copiedId, setCopiedId] = useState<string | null>(null)

  useEffect(() => {
    channelsApi.list()
      .then(setChannels)
      .catch(() => setError('Kanallar yüklenemedi.'))
      .finally(() => setLoading(false))
    invitationsApi.list().then(setInvitations).catch(() => {})
  }, [])

  async function handleCreateInvite() {
    setCreatingInvite(true)
    setError(null)
    try {
      const inv = await invitationsApi.create(inviteRole, 72)
      setInvitations(prev => [inv, ...prev])
    } catch {
      setError('Davet linki oluşturulamadı.')
    } finally {
      setCreatingInvite(false)
    }
  }

  function inviteUrl(token: string) {
    return `${window.location.origin}/register?token=${token}`
  }

  async function handleCopyInvite(inv: Invitation) {
    try {
      await navigator.clipboard.writeText(inviteUrl(inv.token))
      setCopiedId(inv.id)
      setTimeout(() => setCopiedId(null), 2000)
    } catch {
      setError('Panoya kopyalanamadı.')
    }
  }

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

      <div style={{ marginTop: '2rem' }}>
        <h2 className={styles.heading}>Davet Linkleri</h2>
        <div className={styles.form}>
          <select
            className={styles.input}
            value={inviteRole}
            onChange={e => setInviteRole(e.target.value as 'member' | 'admin')}
          >
            <option value="member">Üye</option>
            <option value="admin">Admin</option>
          </select>
          <button
            className={styles.btnPrimary}
            type="button"
            onClick={handleCreateInvite}
            disabled={creatingInvite}
          >
            {creatingInvite ? '…' : 'Davet Linki Oluştur (72 saat)'}
          </button>
        </div>

        {invitations.length > 0 && (
          <ul className={styles.list}>
            {invitations.map(inv => (
              <li key={inv.id} className={styles.item}>
                <span className={`${styles.dot} ${inv.used_at ? styles.dotInactive : styles.dotActive}`} />
                <div className={styles.info}>
                  <span className={styles.name}>{inviteUrl(inv.token)}</span>
                  <span className={styles.meta}>
                    {inv.role === 'admin' ? 'Admin' : 'Üye'} · {inv.used_at ? 'Kullanıldı' : `Son: ${new Date(inv.expires_at).toLocaleString('tr-TR')}`}
                  </span>
                </div>
                {!inv.used_at && (
                  <div className={styles.actions}>
                    <button className={styles.btnSmall} onClick={() => handleCopyInvite(inv)}>
                      {copiedId === inv.id ? 'Kopyalandı' : 'Kopyala'}
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
