import { useEffect, useState } from 'react'

import { matchesApi } from '../api/matches'
import { productsApi } from '../api/products'
import styles from './DashboardPage.module.css'

interface Summary {
  products: number
  matches: number
}

export default function DashboardPage() {
  const [summary, setSummary] = useState<Summary | null>(null)
  const [error, setError] = useState(false)

  useEffect(() => {
    Promise.all([
      productsApi.list(),
      matchesApi.list({ page: 1, per_page: 100 }),
    ])
      .then(([products, matches]) => {
        setSummary({ products: products.length, matches: matches.length })
      })
      .catch(() => setError(true))
  }, [])

  return (
    <div>
      <h2 className={styles.heading}>Gösterge Paneli</h2>
      {error ? (
        <p role="alert">Özet bilgiler yüklenemedi.</p>
      ) : !summary ? (
        <p>Yükleniyor…</p>
      ) : (
        <div className={styles.grid}>
          <section className={styles.card}>
            <span className={styles.value}>{summary.products}</span>
            <span>Aktif ürün</span>
          </section>
          <section className={styles.card}>
            <span className={styles.value}>{summary.matches}</span>
            <span>Son eşleşmeler</span>
          </section>
        </div>
      )}
    </div>
  )
}
