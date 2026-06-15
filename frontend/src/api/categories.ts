import { apiGet } from './client'

export function getCategories(): Promise<string[]> {
  return apiGet('/categories')
}
