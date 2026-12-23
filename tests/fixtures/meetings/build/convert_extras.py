"""把素材里服务端不支持的 .md / .pptx 转成 .txt。

后端材料解析器只注册了 .pdf / .docx / .txt（backend/app/ai/parsers/parser_service.py），
因此 .md 直接按纯文本落盘改名 .txt；.pptx 解压 slideN.xml 抽文字，按页输出。
用法：python convert_extras.py
"""
from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # tests/fixtures/meetings
OUT = ROOT / "_upload"

SLIDE_RE = re.compile(r"ppt/slides/slide(\d+)\.xml$")
TEXT_RE = re.compile(r"<a:t>(.*?)</a:t>", re.S)
PARA_RE = re.compile(r"</a:p>")
TAG_RE = re.compile(r"<[^>]+>")


def unescape(s: str) -> str:
    return (
        s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
        .replace("&apos;", "'").replace("&amp;", "&")
    )


def pptx_to_text(src: Path) -> str:
    pages: list[str] = []
    with zipfile.ZipFile(src) as zf:
        slides = sorted(
            (int(m.group(1)), name)
            for name in zf.namelist()
            if (m := SLIDE_RE.search(name))
        )
        for idx, name in slides:
            xml = zf.read(name).decode("utf-8", "ignore")
            # 一个 </a:p> 视为一段，段内多个 <a:t> 拼接
            paras: list[str] = []
            for raw in PARA_RE.split(xml):
                texts = [unescape(t) for t in TEXT_RE.findall(raw)]
                line = "".join(texts).strip()
                if line:
                    paras.append(line)
            body = "\n".join(f"- {p}" for p in paras) or "（本页无文字）"
            pages.append(f"第 {idx} 页\n{body}")
    return "\n\n".join(pages) + "\n"


def main() -> None:
    done = []
    for meeting_dir in sorted(p for p in ROOT.iterdir() if p.is_dir() and p.name not in {"build", "_upload"}):
        src_dir = meeting_dir / "materials"
        if not src_dir.is_dir():
            continue
        dst_dir = OUT / meeting_dir.name
        dst_dir.mkdir(parents=True, exist_ok=True)
        for f in sorted(src_dir.iterdir()):
            suffix = f.suffix.lower()
            if suffix == ".md":
                target = dst_dir / (f.stem + ".txt")
                shutil.copyfile(f, target)
                done.append((f.name, target.name, "md->txt"))
            elif suffix == ".pptx":
                target = dst_dir / (f.stem + ".txt")
                target.write_text(pptx_to_text(f), encoding="utf-8")
                done.append((f.name, target.name, "pptx->txt"))
    for old, new, how in done:
        print(f"{how:10} {old}  ->  {new}")
    print(f"共 {len(done)} 份")


if __name__ == "__main__":
    main()
