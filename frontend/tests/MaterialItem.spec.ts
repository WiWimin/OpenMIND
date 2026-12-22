import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import MaterialItem from '@/components/MaterialItem.vue'
import type { Material } from '@/types/material'

const material: Material = {
  material_id: 'mat_1',
  meeting_id: 'mtg_1',
  file_name: '项目方案.pdf',
  type: 'pdf',
  source: '会前材料',
  processing_status: 'processed',
  parse_error: null,
  created_at: '2026-10-01T09:10:00+08:00',
}

describe('MaterialItem', () => {
  it('renders the material summary', () => {
    const wrapper = mount(MaterialItem, { props: { material } })
    expect(wrapper.text()).toContain('项目方案.pdf')
    expect(wrapper.text()).toContain('pdf')
    expect(wrapper.text()).toContain('会前材料')
    expect(wrapper.text()).toContain('已解析')
  })

  it('shows the parse error when present', () => {
    const wrapper = mount(MaterialItem, {
      props: { material: { ...material, processing_status: 'failed', parse_error: '无法解析' } },
    })
    expect(wrapper.text()).toContain('解析失败')
    expect(wrapper.text()).toContain('无法解析')
  })

  it('emits delete with the material id', async () => {
    const wrapper = mount(MaterialItem, { props: { material } })
    const deleteButton = wrapper.findAll('.app-button').find((node) => node.text() === '删除')
    await deleteButton?.trigger('click')
    expect(wrapper.emitted('delete')).toEqual([['mat_1']])
  })

  it('emits view with the material id', async () => {
    const wrapper = mount(MaterialItem, { props: { material } })
    const viewButton = wrapper.findAll('.app-button').find((node) => node.text() === '查看详情')
    await viewButton?.trigger('click')
    expect(wrapper.emitted('view')).toEqual([['mat_1']])
  })

  it('shows how many images were recognized', () => {
    const wrapper = mount(MaterialItem, {
      props: {
        material: {
          ...material,
          parse_meta: {
            vision_ocr: { status: 'ok', found: 3, recognized: 2, skipped: 1, error: null },
          },
        },
      },
    })
    expect(wrapper.text()).toContain('已识别 2 张图片')
    expect(wrapper.text()).toContain('跳过 1 张')
  })

  it('marks partial image recognition failures', () => {
    const wrapper = mount(MaterialItem, {
      props: {
        material: {
          ...material,
          parse_meta: {
            vision_ocr: { status: 'partial', found: 2, recognized: 1, skipped: 0, error: 'MODEL_TIMEOUT' },
          },
        },
      },
    })
    expect(wrapper.text()).toContain('已识别 1 张图片（部分失败）')
    // 内部错误码不暴露给用户
    expect(wrapper.text()).not.toContain('MODEL_TIMEOUT')
  })

  it('explains missing vision model instead of staying silent', () => {
    const wrapper = mount(MaterialItem, {
      props: {
        material: {
          ...material,
          parse_meta: {
            vision_ocr: {
              status: 'not_configured',
              found: 2,
              recognized: 0,
              skipped: 0,
              error: 'MODEL_CONFIG_REQUIRED',
            },
          },
        },
      },
    })
    expect(wrapper.text()).toContain('未配置视觉模型')
  })

  it('renders no hint when there were no images', () => {
    const wrapper = mount(MaterialItem, {
      props: {
        material: {
          ...material,
          parse_meta: {
            vision_ocr: { status: 'no_images', found: 0, recognized: 0, skipped: 0, error: null },
          },
        },
      },
    })
    expect(wrapper.find('.material-item__hint').exists()).toBe(false)
  })
})
