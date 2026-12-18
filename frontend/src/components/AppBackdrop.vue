<template>
  <div class="app-backdrop" :class="`app-backdrop--${variant}`" aria-hidden="true">
    <span class="app-backdrop__art" :style="{ '--art': `url(${art})` }" />
    <span class="app-backdrop__veil" />
    <span class="app-backdrop__grain" />

    <!-- 落款：放在导航列底部，既压不住内容，又像书页的章节标记 -->
    <div class="app-backdrop__sign">
      <span class="app-backdrop__sign-rule" />
      <span class="app-backdrop__word">{{ word }}</span>
      <span class="app-backdrop__word-sub">{{ chapter }} · {{ wordSub }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

import mesh from '@/assets/backdrops/mesh.jpg'
import wash from '@/assets/backdrops/wash.jpg'

type BackdropVariant = 'home' | 'meetings' | 'tasks' | 'workflow'

const props = withDefaults(defineProps<{ variant?: BackdropVariant }>(), { variant: 'home' })

const art = computed(() => {
  switch (props.variant) {
    case 'meetings':
      return mesh
    case 'tasks':
      return mesh
    case 'workflow':
      return mesh
    default:
      return wash
  }
})

const word = computed(() => {
  switch (props.variant) {
    case 'meetings':
      return '会而有章'
    case 'tasks':
      return '行而有终'
    case 'workflow':
      return '言而有录'
    default:
      return '会而有得'
  }
})

const chapter = computed(() => {
  switch (props.variant) {
    case 'meetings':
      return '02'
    case 'tasks':
      return '03'
    case 'workflow':
      return '04'
    default:
      return '01'
  }
})

const wordSub = computed(() => {
  switch (props.variant) {
    case 'meetings':
      return 'MEETINGS'
    case 'tasks':
      return 'ACTIONS'
    case 'workflow':
      return 'NOTES'
    default:
      return 'FOCUS'
  }
})
</script>

<style scoped>
/* 一张柔光铺满全站：主页极光、会议玻璃光斑、任务地平线 */
.app-backdrop {
  position: fixed;
  inset: 0;
  z-index: 0;
  overflow: hidden;
  pointer-events: none;
  user-select: none;
  background-color: #f5f8fd;
}

.app-backdrop__art {
  position: absolute;
  inset: 0;
  background-image: var(--art);
  background-repeat: no-repeat;
  background-size: cover;
  background-position: center;
  filter: saturate(0.92) brightness(1.02);
}

.app-backdrop--meetings .app-backdrop__art {
  background-size: 118%;
  background-position: 62% 30%;
}

.app-backdrop--tasks .app-backdrop__art {
  background-size: 132%;
  background-position: 18% 14%;
}

.app-backdrop--workflow .app-backdrop__art {
  background-size: 126%;
  background-position: 30% 78%;
}

/* 一层薄雾：把画面压到“空气”的浓度，卡片和字才压得住 */
.app-backdrop__veil {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(180deg, rgba(251, 253, 255, 0.34) 0%, rgba(248, 251, 255, 0.12) 46%, rgba(244, 248, 255, 0.3) 100%),
    radial-gradient(110% 70% at 50% 0%, rgba(255, 255, 255, 0.42), rgba(255, 255, 255, 0) 62%);
}

/* 任务页留白多，雾再厚一点，让空白处保持安静 */
.app-backdrop--tasks .app-backdrop__veil {
  background:
    linear-gradient(180deg, rgba(252, 253, 255, 0.5) 0%, rgba(250, 252, 255, 0.42) 52%, rgba(246, 250, 255, 0.5) 100%),
    radial-gradient(110% 70% at 50% 0%, rgba(255, 255, 255, 0.5), rgba(255, 255, 255, 0) 62%);
}

/* 落款：放在导航列底部，既压不住内容，又像书页的章节标记 */
.app-backdrop__sign {
  position: absolute;
  left: 1.55rem;
  bottom: 5.6rem;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.app-backdrop__sign-rule {
  width: 2.3rem;
  height: 1px;
  background: rgba(38, 62, 104, 0.28);
}

.app-backdrop__word {
  color: rgba(38, 62, 104, 0.5);
  font-family: var(--font-slogan), var(--font-sans);
  font-size: 1.15rem;
  letter-spacing: 0.2em;
  line-height: 1.1;
  white-space: nowrap;
}

.app-backdrop__word-sub {
  color: rgba(38, 62, 104, 0.46);
  font-family: var(--font-sans);
  font-size: 0.5rem;
  letter-spacing: 0.26em;
}

/* 有页脚的页面不落款，避免压文本 */
.app-backdrop--meetings .app-backdrop__sign,
.app-backdrop--workflow .app-backdrop__sign {
  display: none;
}

.app-backdrop__grain {
  position: absolute;
  inset: 0;
  opacity: 0.35;
  mix-blend-mode: multiply;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='3'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='140' height='140' filter='url(%23n)' opacity='0.03'/%3E%3C/svg%3E");
}

@media (max-width: 900px) {
  .app-backdrop__sign {
    left: 1.5rem;
    bottom: 1.35rem;
  }

  .app-backdrop__sign-rule {
    width: 2rem;
  }

  .app-backdrop__word {
    font-size: 1rem;
  }
}
</style>
