import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../api/client'
import { productsApi, Product } from '../api/products'
import styles from './ProductsPage.module.css'

export default function ProductsPage() {
  const [products, setProducts] = useState<Product[]>([])
  const [loading, setLoading] = useState(true)
  const [newName, setNewName] = useState('')
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    productsApi.list()
      .then(setProducts)
      .catch(() => setError('Ürünler yüklenemedi.'))
      .finally(() => setLoading(false))
  }, [])

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault()
    if (!newName.trim()) return
    setCreating(true)
    setError(null)
    try {
      const p = await productsApi.create(newName.trim())
      setProducts(prev => [p, ...prev])
      setNewName('')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Oluşturulamadı.')
    } finally {
      setCreating(false)
    }
  }

  async function handleToggle(p: Product) {
    try {
      const updated = await productsApi.update(p.id, { is_active: !p.is_active })
      setProducts(prev => prev.map(x => x.id === p.id ? updated : x))
    } catch {
      setError('Güncelleme başarısız.')
    }
  }

  async function handleDelete(id: string) {
    if (!confirm('Bu ürünü silmek istediğinize emin misiniz?')) return
    try {
      await productsApi.delete(id)
      setProducts(prev => prev.filter(x => x.id !== id))
    } catch {
      setError('Silinemedi.')
    }
  }

  return (
    <div>
      <h2 className={styles.heading}>Takip Ettiğim Ürünler</h2>

      <form onSubmit={handleCreate} className={styles.addRow}>
        <input
          className={styles.input}
          placeholder="Yeni ürün adı…"
          value={newName}
          onChange={e => setNewName(e.target.value)}
          required
        />
        <button className={styles.btnPrimary} type="submit" disabled={creating}>
          {creating ? '…' : 'Ekle'}
        </button>
      </form>

      {error && <p className={styles.error}>{error}</p>}

      {loading ? (
        <p className={styles.muted}>Yükleniyor…</p>
      ) : products.length === 0 ? (
        <p className={styles.muted}>Henüz ürün eklenmemiş.</p>
      ) : (
        <ul className={styles.list}>
          {products.map(p => (
            <li key={p.id} className={styles.item}>
              <span className={`${styles.dot} ${p.is_active ? styles.dotActive : styles.dotInactive}`} />
              <Link to={`/products/${p.id}`} className={styles.name}>{p.name}</Link>
              <div className={styles.actions}>
                <button
                  className={styles.btnSmall}
                  onClick={() => handleToggle(p)}
                  title={p.is_active ? 'Pasif yap' : 'Aktif yap'}
                >
                  {p.is_active ? 'Pasif' : 'Aktif'}
                </button>
                <button
                  className={`${styles.btnSmall} ${styles.btnDanger}`}
                  onClick={() => handleDelete(p.id)}
                >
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
