"""回答前的证据与前提校验。

提示词只能「劝」模型别编，实测小模型经常把本公司数据说成竞争对手的数据，
或者顺着用户给的假前提往下答。这里把两件最容易错的事做成确定性检查：

1. 外部主体检查：问题问的是竞争对手/行业/友商，而这些词在检索到的证据里
   根本没出现，说明材料里确实没有这块信息，直接回「资料中没有」；
2. 前提核对：问题带「既然 / 不是说 / 明明」这类断言时，先让模型用一句话
   判断该断言在材料里是否成立，再把结论塞回正式回答的上下文。
"""

from __future__ import annotations

import re

# 只放「材料之外」的主体：这些对象的信息不可能从本公司会议资料里推出来，
# 一旦问题和证据里都只出现词本身，就说明没有依据。
_EXTERNAL_TERMS = (
    "竞争对手",
    "竞品",
    "友商",
    "同行",
    "行业均价",
    "市场均价",
    "行业平均",
    "行业标准价",
    "其他公司",
    "整个市场",
    "大盘",
)

_PREMISE_MARKERS = (
    "既然",
    "不是说",
    "不是已经",
    "明明",
    "不是早就",
    "主要靠",
    "主要是因为",
)

_MISSING_TEMPLATE = (
    "这次会议的资料和记录里没有提到{term}的信息，资料中没有这项内容，无法回答。"
)


def missing_external_subject(question: str, contexts: list[str]) -> str | None:
    """问题点名了外部主体、但证据里完全没出现时，返回应直接回给用户的话。"""
    text = "\n".join(contexts)
    for term in _EXTERNAL_TERMS:
        if term in question and term not in text:
            return _MISSING_TEMPLATE.format(term=term)
    return None


def needs_premise_check(question: str) -> bool:
    return any(marker in question for marker in _PREMISE_MARKERS)


def build_premise_check(question: str, contexts: list[str]) -> list[dict[str, str]]:
    """一步式事实核对：只要求输出一句结论，尽量压小额外延迟。"""
    joined = "\n\n".join(contexts)
    system = (
        "你要核对用户问题里隐含的断言是否与材料一致。\n"
        "步骤：先找出断言涉及的对象（谁、什么状态、多少），再看材料里该对象的真实状态。\n"
        "若材料显示的状态与断言不同（例如断言「已经一起发」，材料写「未排期」；"
        "断言「已签独家」，材料写「改为区域优先」；断言「靠某区域拉动」，"
        "材料只给占比未给增长归因），一律判「不成立」，并写出材料里的正确说法。\n"
        "只输出一行，格式固定为：\n"
        "成立｜<材料中支持该断言的原句>\n"
        "不成立｜<材料中的正确说法，尽量引用原句>\n"
        "没有依据｜<材料里缺失的信息>\n"
        "不要解释，不要复述问题，不要补充材料之外的内容。"
    )
    user = f"问题：{question}\n\n材料：\n{joined}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


_PREMISE_LINE = re.compile(r"^(成立|不成立|没有依据)\s*[｜|:：]\s*(.*)$")


def parse_premise(text: str) -> tuple[str, str]:
    """把核对结果解析成 (状态, 说明)；解析不出就当没有依据。"""
    for raw in (text or "").strip().splitlines():
        line = raw.strip().strip("-*# ")
        match = _PREMISE_LINE.match(line)
        if match:
            return match.group(1), match.group(2).strip()[:120]
    return "没有依据", (text or "").strip().replace("\n", " ")[:120]


def premise_instruction(status: str, note: str) -> str:
    """把核对结论写成给正式回答的一条硬指令。"""
    if status == "不成立":
        return (
            f"前提核对结果：问题里的前提不成立。材料中的正确说法是：{note}。"
            "第一句必须用「不是这样」开头纠正这个前提，并给出上面的正确说法，"
            "不得顺着问题回答，也不得先复述用户的前提。"
        )
    if status == "成立":
        return f"前提核对结果：前提成立（依据：{note}）。可以按问题继续回答。"
    return (
        f"前提核对结果：材料中没有支持该前提的依据（缺：{note}）。"
        "第一句先说明资料里没有这个说法，再说明能确认的相关事实。"
    )
