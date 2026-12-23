import { expect, test } from '@playwright/test'

import { createMeeting, openLocalSync, register, uniqueName } from './support'

/**
 * 合成目录句柄：权限状态存 sessionStorage（'e2e-perm'，缺省 granted），
 * 这样即使刷新页面也能保持用例设定的权限，避免驱动系统目录选择框。
 */
async function stubDirectoryPicker(page: import('@playwright/test').Page): Promise<void> {
  await page.addInitScript(() => {
    const w = window as unknown as {
      showDirectoryPicker?: () => Promise<unknown>
    }
    const permState = (): PermissionState =>
      (window.sessionStorage.getItem('e2e-perm') as PermissionState | null) ?? 'granted'
    const makeHandle = (): Record<string, unknown> => ({
      kind: 'directory',
      name: 'e2e-fixture-dir',
      values: async function* () {
        yield {
          kind: 'file',
          name: 'e2e-note.txt',
          getFile: async () => new File(['hello'], 'e2e-note.txt', { type: 'text/plain' }),
        }
      },
      getDirectoryHandle: async () => makeHandle(),
      getFileHandle: async () => ({
        createWritable: async () => ({ write: async () => {}, close: async () => {} }),
      }),
      queryPermission: async () => permState(),
      requestPermission: async () => permState(),
    })
    w.showDirectoryPicker = async () => makeHandle()
  })
}

test.describe('本地文件夹同步（会议管理页）', () => {
  test('浏览器不支持目录访问时给出明确降级提示', async ({ page }) => {
    await page.addInitScript(() => {
      delete (window as Window & { showDirectoryPicker?: unknown }).showDirectoryPicker
    })

    const userName = uniqueName('e2e-local')
    const meetingTitle = `E2E 本地目录会议 ${Date.now()}`

    await register(page, userName)
    await createMeeting(page, meetingTitle)
    await openLocalSync(page, meetingTitle)

    await expect(page.getByText('本地文件夹不可用', { exact: true })).toBeVisible()
    const bindButton = page.getByRole('button', { name: '绑定本地文件夹', exact: true })
    await expect(bindButton).toBeDisabled()
  })

  test('绑定本地文件夹后可直接同步并得到最新状态', async ({ page }) => {
    await stubDirectoryPicker(page)

    const userName = uniqueName('e2e-sync')
    const meetingTitle = `E2E 同步会议 ${Date.now()}`
    await register(page, userName)
    await createMeeting(page, meetingTitle)
    await openLocalSync(page, meetingTitle)

    // 1) 未绑定 → 打开绑定弹窗并选择目录
    await page.getByRole('button', { name: '绑定本地文件夹', exact: true }).click()
    const dialog = page.getByRole('dialog', { name: '绑定本地文件夹' })
    await expect(dialog).toBeVisible()
    await dialog.getByRole('button', { name: '选择本地文件夹', exact: true }).click()
    await expect(dialog.getByText('本地文件夹已绑定', { exact: false })).toBeVisible()
    await dialog.getByRole('button', { name: '完成', exact: true }).click()

    // 2) 状态条切换为已连接，并出现「同步」入口
    await expect(page.getByText('本地文件夹：e2e-fixture-dir', { exact: false })).toBeVisible()
    const syncButton = page.getByRole('button', { name: '同步', exact: true })
    await expect(syncButton).toBeVisible()

    // 3) 手点同步 → 空目录应判定为「已是最新」而不是失败
    await syncButton.click()
    await expect(page.getByText('已是最新，无需同步', { exact: false })).toBeVisible({
      timeout: 30_000,
    })
  })

  test('权限过期给出恢复入口并可一键恢复（无需重新选目录）', async ({ page }) => {
    await stubDirectoryPicker(page)

    const userName = uniqueName('e2e-perm')
    const meetingTitle = `E2E 权限会议 ${Date.now()}`
    await register(page, userName)
    await createMeeting(page, meetingTitle)
    await openLocalSync(page, meetingTitle)

    await page.getByRole('button', { name: '绑定本地文件夹', exact: true }).click()
    const dialog = page.getByRole('dialog', { name: '绑定本地文件夹' })
    await dialog.getByRole('button', { name: '选择本地文件夹', exact: true }).click()
    await expect(dialog.getByText('本地文件夹已绑定', { exact: false })).toBeVisible()
    await dialog.getByRole('button', { name: '完成', exact: true }).click()

    // 权限被浏览器撤销 → 页面回到前台时状态条刷新为过期并给出「恢复权限」
    // （合成的目录句柄无法跨刷新持久化，这里用 visibility/focus 触发权限探测）
    await page.evaluate(() => {
      window.sessionStorage.setItem('e2e-perm', 'prompt')
      window.dispatchEvent(new Event('focus'))
    })
    await expect(page.getByText('本地文件夹权限已过期', { exact: false })).toBeVisible()
    const restoreButton = page.getByRole('button', { name: '恢复权限', exact: true })
    await expect(restoreButton).toBeVisible()

    // 权限恢复（句柄仍在，无需重新选目录）：状态条入口打开配置弹窗 → 弹窗内「恢复权限」
    await page.evaluate(() => {
      window.sessionStorage.setItem('e2e-perm', 'granted')
    })
    await restoreButton.click()
    const setup = page.getByRole('dialog', { name: '绑定本地文件夹' })
    await expect(setup).toBeVisible()
    await setup.getByRole('button', { name: '恢复权限', exact: true }).click()
    await expect(setup.getByText('本地文件夹权限已恢复', { exact: false })).toBeVisible()
    await setup.getByRole('button', { name: '完成', exact: true }).click()

    // 状态条回到已连接，且「同步」入口重新可用
    await expect(page.getByText('本地文件夹：e2e-fixture-dir', { exact: false })).toBeVisible()
    await expect(page.getByRole('button', { name: '同步', exact: true })).toBeVisible()
  })
})
