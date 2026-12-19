import { beforeEach, describe, expect, it, vi } from 'vitest'

import http from '@/api/client'
import {
  handleUnauthorized,
  resetUnauthorizedState,
  setUnauthorizedHandler,
} from '@/api/unauthorized'
import { getToken, setToken } from '@/utils/authToken'

const AUTH_ERROR = {
  status: 'error',
  error_code: 'AUTH_REQUIRED',
  message: '登录状态已失效，请重新登录',
  retryable: false,
}

/** 取出 axios 响应拦截器的 reject 回调，直接喂一个 401 错误 */
function rejectWith401(url: string): Promise<unknown> {
  const interceptor = (
    http.interceptors.response as unknown as {
      handlers: Array<{ rejected: (error: unknown) => Promise<unknown> }>
    }
  ).handlers[0]!
  return interceptor
    .rejected({
      config: { url },
      response: { status: 401, data: AUTH_ERROR },
      message: 'Request failed with status code 401',
    })
    .catch((error: unknown) => error)
}

describe('登录失效的全局处理', () => {
  beforeEach(() => {
    window.localStorage.clear()
    resetUnauthorizedState()
    setUnauthorizedHandler(null)
  })

  it('普通请求 401 时清掉本地 token，并只通知一次全局处理器', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    setToken('token-1')

    await rejectWith401('/meetings')
    await rejectWith401('/tasks')

    expect(getToken()).toBeNull()
    expect(handler).toHaveBeenCalledTimes(1)
  })

  it('登录接口返回 401 时不触发全局跳转，保留已填会话状态', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    setToken('token-1')

    await rejectWith401('/auth/login')

    expect(handler).not.toHaveBeenCalled()
    expect(getToken()).toBe('token-1')
  })

  it('重新登录后再次过期仍会触发处理', () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)

    handleUnauthorized()
    resetUnauthorizedState()
    handleUnauthorized()

    expect(handler).toHaveBeenCalledTimes(2)
  })
})
