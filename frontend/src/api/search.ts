import http from '@/api/client'
import type { ApiSuccess } from '@/types/api'
import type { SearchResult } from '@/types/search'
import { unwrapData } from '@/utils/apiEnvelope'

export interface SearchParams {
  q: string
  /** 每种类型最多返回条数（总数见 counts） */
  limit?: number
}

export async function searchAll(params: SearchParams): Promise<SearchResult> {
  const { data } = await http.get<ApiSuccess<SearchResult> | SearchResult>('/search', {
    params,
  })
  return unwrapData(data)
}
