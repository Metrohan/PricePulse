import { api } from './client'

export interface Rule {
  id: string
  rule_type: 'include' | 'required' | 'exclude'
  value: string
  created_at: string
}

export interface Product {
  id: string
  name: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface ProductDetail extends Product {
  rules: Rule[]
}

export interface TestMatchResult {
  matched: boolean
  matched_include: string[]
  matched_required: string[]
  missing_required: string[]
  matched_exclude: string[]
  reason: string
}

export const productsApi = {
  list: () => api.get<Product[]>('/products'),
  get: (id: string) => api.get<ProductDetail>(`/products/${id}`),
  create: (name: string) => api.post<Product>('/products', { name }),
  update: (id: string, data: { name?: string; is_active?: boolean }) =>
    api.patch<Product>(`/products/${id}`, data),
  delete: (id: string) => api.delete<void>(`/products/${id}`),
  addRule: (productId: string, rule_type: Rule['rule_type'], value: string) =>
    api.post<Rule>(`/products/${productId}/rules`, { rule_type, value }),
  deleteRule: (productId: string, ruleId: string) =>
    api.delete<void>(`/products/${productId}/rules/${ruleId}`),
  testMatch: (productId: string, text: string) =>
    api.post<TestMatchResult>(`/products/${productId}/test-match`, { text }),
}
