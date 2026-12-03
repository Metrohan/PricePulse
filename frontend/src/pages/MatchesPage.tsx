import { useEffect, useState } from 'react'
import { matchesApi, Match } from '../api/matches'
import styles from './MatchesPage.module.css'

function formatDate(iso: string) {
  return new Date(iso).toLocaleString('tr-TR', {
    day: '2-digit', month: 'short', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

export default function MatchesPage() {
  const [matches, setMatches] = useState<Match[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)
  const [page, setPage] = useState(1)
  const [retryKey, setRetryKey] = useState(0)
  const [hasMore, setHasMore] = useState(true)
  const PER_PAGE = 20

  useEffect(() => {
    setLoading(true)
    setError(false)
    matchesApi.list({ page, per_page: PER_PAGE })
      .then(data => {
        setMatches(data)
        setHasMore(data.length === PER_PAGE)
      })
      .catch(() => setError(true))
      .finally(() => setLoading(false))
  }, [page, retryKey])

  return (
    <div>
      <h2 className={styles.heading}>Eşleşmeler</h2>

      {loading ? (
        <p className={styles.muted}>Yükleniyor…</p>
      ) : error ? (
        <div className={styles.muted} role="alert">
          <p>Eşleşmeler yüklenemedi.</p>
          <button type="button" onClick={() => setRetryKey(key => key + 1)}>
            Tekrar Dene
          </button>
        </div>
      ) : matches.length === 0 ? (
        <p className={styles.muted}>Henüz eşleşme bulunamadı.</p>
      ) : (
        <>
          <ul className={styles.list}>
            {matches.map(m => (
              <li key={m.id} className={styles.card}>
                <div className={styles.cardTop}>
                  <span className={styles.product}>{m.product_name}</span>
                  <span className={styles.channel}>{m.channel_name}</span>
                  <a
                    href={m.message_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className={styles.link}
                  >
                    Mesajı Gör →
                  </a>
                </div>
                {m.caption && <p className={styles.caption}>{m.caption}</p>}
                <div className={styles.cardBottom}>
                  <span className={styles.time}>{formatDate(m.created_at)}</span>
                  {m.notified_at
                    ? <span className={styles.notified}>✓ Bildirim gönderildi</span>
                    : <span className={styles.pending}>Bildirim bekleniyor</span>}
                </div>
              </li>
            ))}
          </ul>

          <div className={styles.pagination}>
            <button
              className={styles.pageBtn}
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
            >
              ← Önceki
            </button>
            <span className={styles.pageNum}>Sayfa {page}</span>
            <button
              className={styles.pageBtn}
              onClick={() => setPage(p => p + 1)}
              disabled={!hasMore}
            >
              Sonraki →
            </button>
          </div>
        </>
      )}
    </div>
  )
}
