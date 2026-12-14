import axios, { type AxiosError, type AxiosInstance } from 'axios'

import { handleUnauthorized } from '@/api/unauthorized'
import type { ApiError } from '@/types/api'
import { clearToken, getToken } from '@/utils/authToken'

const baseURL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

/** API 根地址（供 fetch 类调用，如 SSE 流式问答，复用同一 base URL） */
export const apiBaseUrl = baseURL

export const http: AxiosInstance = axios.create({
  baseURL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

/** 登录/注册本身返回 401 时只提示，不触发「登录失效」的全局跳转 */
const AUTH_ENTRY_PATHS = ['/auth/login', '/auth/register']

function isAuthEntry(url: string | undefined): boolean {
  return Boolean(url) && AUTH_ENTRY_PATHS.some((path) => url!.includes(path))
}

http.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiError>) => {
    const status = error.response?.status
    const payload = error.response?.data
    if (status === 401 && !isAuthEntry(error.config?.url)) {
      clearToken()
      handleUnauthorized()
    }
    if (payload && typeof payload === 'object' && 'error_code' in payload) {
      return Promise.reject(payload)
    }
    return Promise.reject({
      status: 'error',
      error_code: 'NETWORK_ERROR',
      message: error.message,
      retryable: true,
    } satisfies ApiError)
  },
)

export default http
