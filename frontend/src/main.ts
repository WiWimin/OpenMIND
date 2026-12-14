import { createApp } from 'vue'
import { createPinia } from 'pinia'

import '@/assets/main.css'

import App from './App.vue'
import router from './router'
import { setUnauthorizedHandler } from '@/api/unauthorized'
import { ROUTE_NAMES } from '@/constants/routeNames'
import { useAuthStore } from '@/stores/auth'

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(router)

// 登录态失效（任意请求返回 401）时统一清空会话并回到登录页，避免各页面各自报“加载失败”
setUnauthorizedHandler(() => {
  const auth = useAuthStore(pinia)
  auth.reset()
  const current = router.currentRoute.value
  if (current.name === ROUTE_NAMES.login) {
    return
  }
  void router.replace({
    name: ROUTE_NAMES.login,
    query: { redirect: current.fullPath },
  })
})

app.mount('#app')
