import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import * as authApi from '@/api/auth'
import { resetUnauthorizedState } from '@/api/unauthorized'
import type { AuthUser, LoginPayload, RegisterPayload } from '@/types/auth'
import { clearToken, getToken, setToken } from '@/utils/authToken'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(getToken())
  const user = ref<AuthUser | null>(null)

  const isAuthenticated = computed(() => Boolean(token.value))

  function reset(): void {
    token.value = null
    user.value = null
    clearToken()
  }

  function setSession(accessToken: string, currentUser: AuthUser): void {
    token.value = accessToken
    user.value = currentUser
    setToken(accessToken)
    // 新会话重置「登录失效已提示」状态，保证下次过期仍能跳转登录页
    resetUnauthorizedState()
  }

  async function login(payload: LoginPayload): Promise<AuthUser> {
    const result = await authApi.login(payload)
    setSession(result.access_token, result.user)
    return result.user
  }

  async function register(payload: RegisterPayload): Promise<AuthUser> {
    const result = await authApi.register(payload)
    setSession(result.access_token, result.user)
    return result.user
  }

  async function loadCurrentUser(): Promise<AuthUser | null> {
    if (!token.value) {
      return null
    }
    if (user.value) {
      return user.value
    }
    user.value = await authApi.fetchCurrentUser()
    return user.value
  }

  async function logout(): Promise<void> {
    try {
      await authApi.logout()
    } catch {
      // 退出接口失败不应阻塞本地登出
    }
    reset()
  }

  return { token, user, isAuthenticated, login, register, loadCurrentUser, logout, reset }
})
