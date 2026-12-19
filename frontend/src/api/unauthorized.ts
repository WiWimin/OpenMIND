/**
 * 登录失效（401）的全局处理中枢。
 *
 * axios（`api/client.ts`）与 SSE（`api/sse.ts`）都从这里拿处理器，
 * 应用入口负责注册真正的「清会话 + 跳登录页」动作。
 */

type UnauthorizedHandler = () => void

let unauthorizedHandler: UnauthorizedHandler | null = null
/** 一次会话内只处理一次：并发请求同时 401 时不该重复提示、重复跳转 */
let unauthorizedHandled = false

/** 注册全局登录失效处理（在应用入口调用） */
export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  unauthorizedHandler = handler
}

/** 处理 401：标记本次会话已失效并通知应用 */
export function handleUnauthorized(): void {
  if (unauthorizedHandled) {
    return
  }
  unauthorizedHandled = true
  unauthorizedHandler?.()
}

/** 登录成功后重置，让下一次过期还能正常触发提示 */
export function resetUnauthorizedState(): void {
  unauthorizedHandled = false
}
