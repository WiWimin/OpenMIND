// @vitest-environment node
// 需要 Node 的 WebCrypto（jsdom 环境没有 crypto.subtle，哈希会退化为 null）
import { describe, expect, it } from 'vitest'

import { hashLocalContent, hashLocalFile } from '@/services/localSync/hashLocal'
import { normalizeText } from '@/services/localSync/normalize'
import { hashText } from '@/utils/localFileSystem'

describe('hashLocalContent：写盘前算哈希', () => {
  it('文本按规范化口径算，与远端快照同值', async () => {
    const remote = normalizeText('甲\n乙\n')
    const local = await hashLocalContent('甲\r\n乙\r\n', '纪要/会议纪要_周会.md')
    expect(local).toMatch(/^sha256:[0-9a-f]{64}$/)
    expect(local).toBe(await hashText(remote))
  })

  it('二进制按字节算', async () => {
    const blob = new Blob([new Uint8Array([1, 2, 3, 4])], { type: 'application/pdf' })
    const hash = await hashLocalContent(blob, '方案.pdf')
    expect(hash).toMatch(/^sha256:[0-9a-f]{64}$/)
  })
})

describe('hashLocalFile：读盘后算哈希', () => {
  it('CRLF 文件与 LF 内容哈希一致（用户没改也判为未修改）', async () => {
    const crlf = new File(['甲\r\n乙\r\n'], '会议记录_20261223-1010.md', { type: 'text/plain' })
    const lf = new File(['甲\n乙\n'], '会议记录_20261223-1010.md', { type: 'text/plain' })
    const a = await hashLocalFile(crlf, '会议记录_20261223-1010.md')
    const b = await hashLocalFile(lf, '会议记录_20261223-1010.md')
    expect(a).toBe(b)
    expect(a).toBe(await hashText('甲\n乙\n'))
  })

  it('二进制文件不被规范化', async () => {
    const file = new File([new Uint8Array([0x0d, 0x0a, 0x00])], '录音.m4a')
    const hash = await hashLocalFile(file, '录音.m4a')
    expect(hash).toMatch(/^sha256:[0-9a-f]{64}$/)
  })
})
