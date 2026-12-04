import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { productsApi, ProductDetail, Rule, TestMatchResult } from '../api/products'
import styles from './ProductDetailPage.module.css'

const RULE_LABELS: Record<Rule['rule_type'], string> = {
  include: 'İçermeli',
  required: 'Zorunlu',
  exclude: 'Hariç tut',
}

const RULE_COLORS: Record<Rule['rule_type'], string> = {
  include: styles.tagInclude,
  required: styles.tagRequired,
  exclude: styles.tagExclude,
}

export default function ProductDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [product, setProduct] = useState<ProductDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [ruleType, setRuleType] = useState<Rule['rule_type']>('include')
  const [ruleValue, setRuleValue] = useState('')
  const [addingRule, setAddingRule] = useState(false)

  const [sampleText, setSampleText] = useState('')
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState<TestMatchResult | null>(null)

  useEffect(() => {
    if (!id) return
    productsApi.get(id)
      .then(setProduct)
      .catch(() => setError('Ürün yüklenemedi.'))
      .finally(() => setLoading(false))
  }, [id])

  async function handleAddRule(e: React.FormEvent) {
    e.preventDefault()
    if (!id || !ruleValue.trim()) return
    const items = ruleValue.split(',').map(v => v.trim()).filter(Boolean)
    if (items.length === 0) return
    setAddingRule(true)
    setError(null)
    try {
      const added: Rule[] = []
      for (const item of items) {
        added.push(await productsApi.addRule(id, ruleType, item))
      }
      setProduct(prev => prev ? { ...prev, rules: [...prev.rules, ...added] } : prev)
      setRuleValue('')
      setTestResult(null)
    } catch {
      setError('Kural eklenemedi.')
    } finally {
      setAddingRule(false)
    }
  }

  async function handleDeleteRule(ruleId: string) {
    if (!id) return
    try {
      await productsApi.deleteRule(id, ruleId)
      setProduct(prev => prev ? { ...prev, rules: prev.rules.filter(r => r.id !== ruleId) } : prev)
      setTestResult(null)
    } catch {
      setError('Kural silinemedi.')
    }
  }

  async function handleTestMatch(e: React.FormEvent) {
    e.preventDefault()
    if (!id || !sampleText.trim()) return
    setTesting(true)
    setError(null)
    try {
      const result = await productsApi.testMatch(id, sampleText.trim())
      setTestResult(result)
    } catch {
      setError('Test çalıştırılamadı.')
    } finally {
      setTesting(false)
    }
  }

  if (loading) return <p>Yükleniyor…</p>
  if (!product) return <p>Ürün bulunamadı.</p>

  return (
    <div>
      <button onClick={() => navigate('/products')} className={styles.back}>← Geri</button>

      <h2 className={styles.heading}>{product.name}</h2>
      <p className={styles.meta}>
        Durum: <strong>{product.is_active ? 'Aktif' : 'Pasif'}</strong>
      </p>

      {error && <p className={styles.error}>{error}</p>}

      <section className={styles.section}>
        <h3 className={styles.subheading}>Eşleşme Kuralları</h3>

        <form onSubmit={handleAddRule} className={styles.ruleForm}>
          <select
            className={styles.select}
            value={ruleType}
            onChange={e => setRuleType(e.target.value as Rule['rule_type'])}
          >
            <option value="include">İçermeli</option>
            <option value="required">Zorunlu</option>
            <option value="exclude">Hariç tut</option>
          </select>
          <input
            className={styles.input}
            placeholder="Anahtar kelime (virgülle toplu eklenebilir)…"
            value={ruleValue}
            onChange={e => setRuleValue(e.target.value)}
            required
          />
          <button className={styles.btnPrimary} type="submit" disabled={addingRule}>
            {addingRule ? '…' : 'Ekle'}
          </button>
        </form>

        {product.rules.length === 0 ? (
          <p className={styles.muted}>Henüz kural eklenmemiş.</p>
        ) : (
          <ul className={styles.ruleList}>
            {product.rules.map(r => (
              <li key={r.id} className={styles.ruleItem}>
                <span className={`${styles.tag} ${RULE_COLORS[r.rule_type]}`}>
                  {RULE_LABELS[r.rule_type]}
                </span>
                <span className={styles.ruleValue}>{r.value}</span>
                <button
                  className={styles.removeBtn}
                  onClick={() => handleDeleteRule(r.id)}
                  title="Kuralı sil"
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className={styles.section}>
        <h3 className={styles.subheading}>Kural Test Et</h3>
        <form onSubmit={handleTestMatch} className={styles.ruleForm}>
          <input
            className={styles.input}
            placeholder="Örnek Telegram indirim mesajı yapıştır…"
            value={sampleText}
            onChange={e => setSampleText(e.target.value)}
            required
          />
          <button className={styles.btnPrimary} type="submit" disabled={testing}>
            {testing ? '…' : 'Test Et'}
          </button>
        </form>
        {testResult && (
          <p
            className={styles.meta}
            style={{
              marginTop: '0.75rem',
              color: testResult.matched ? '#16a34a' : '#dc2626',
              fontWeight: 600,
            }}
          >
            {testResult.matched ? '✓ ' : '✗ '}
            {testResult.reason}
          </p>
        )}
      </section>
    </div>
  )
}
