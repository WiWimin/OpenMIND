export type MaterialProcessingStatus = 'uploaded' | 'processing' | 'processed' | 'failed'

/** 图片识别统计（parse_meta.vision_ocr）：status 见后端 ai-design.md 6.6 */
export interface VisionOcrMeta {
  status: 'ok' | 'partial' | 'failed' | 'not_configured' | 'no_images' | 'disabled'
  found: number
  recognized: number
  skipped: number
  /** 因输出 token 上限被截断的图片数 */
  truncated?: number
  error: string | null
}

export interface MaterialParseMeta {
  vision_ocr?: VisionOcrMeta
}

export interface Material {
  material_id: string
  meeting_id: string
  file_name: string
  type: string
  source: string | null
  processing_status: MaterialProcessingStatus
  parse_error: string | null
  /** 解析元信息：含图片识别结果，未识别时为 null */
  parse_meta?: MaterialParseMeta | null
  // 本地工作区同步：文件字节数（后端未返回时为 null）
  file_size?: number | null
  created_at: string
}

export interface MaterialUploadPayload {
  file: File
  source?: string
  material_type?: string
  // 幂等键：同键重复提交返回已有实体
  client_op_id?: string | null
}

/** 上传失败展示信息：parse=解析失败（422 FILE_PARSE_FAILED），upload=上传/网络等其他失败 */
export interface MaterialUploadError {
  kind: 'parse' | 'upload'
  message: string
}
