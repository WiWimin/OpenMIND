export type SearchHitType = 'meeting' | 'record' | 'minutes' | 'material' | 'task'

export interface SearchHit {
  hit_type: SearchHitType
  hit_id: string
  title: string
  subtitle: string | null
  /** 正文命中片段（标题类命中为 null） */
  snippet: string | null
  meeting_id: string | null
  meeting_title: string | null
  updated_at: string | null
}

export type SearchCounts = Record<SearchHitType, number>

export interface SearchResult {
  query: string
  /** 本次返回的条目数（各类型按 limit 截断后之和） */
  returned: number
  /** 各类型真实命中总数，不受 limit 影响 */
  counts: SearchCounts
  items: SearchHit[]
}
