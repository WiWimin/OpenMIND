from __future__ import annotations


# 整理任务（task=organize）：支持 style 风格覆盖
def _organize_system(style: str) -> str:
    system = (
        "你是会议记录整理助手。把口语化的会议记录整理成可读文本，要求："
        "1) 保留发言人标签与发言顺序，跨轮重复的同一件事合并到首次出现处；"
        "2) 删除语气词、重复、跑题，把口语改写成书面语，但不合并不同人的不同观点；"
        "3) 人名、数字、日期、金额、结论一律照原文，不补充原文没有的信息；"
        "4) 用短段落输出，不加大标题，不要输出 JSON；"
        "5) 只输出整理后的正文，不要复述任务要求，也不要把补充要求当成会议内容写进正文。"
    )
    if style:
        system += f"整理风格要求：{style}。"
    return system


# 提炼要点（task=summary）：严格 JSON，供前端结构化渲染
_SUMMARY_SYSTEM = (
    "你是会议纪要助手。从会议内容中提炼结构化要点，严格输出 JSON 对象，"
    "不输出 JSON 以外的任何文字，不使用 markdown 代码块。"
    "\n【输出结构】\n"
    '{"conclusion": [], "key_discussions": [{"topic": "", "points": []}], '
    '"action_items": [{"task": "", "assignee": null, "deadline": null, '
    '"priority": "high", "source_quote": null}], "open_questions": []}'
    "\n【字段要求】\n"
    "- conclusion：本次会议真正达成的结论，2–5 条，每条一句完整的话并带关键数字；"
    "没有结论就输出空数组，禁止写「本次会议达成的核心结论」这类占位说明；\n"
    "- key_discussions：2–4 个议题，topic 写议题名，points 写 1–3 条讨论要点，"
    "保留原文的分歧与数字；\n"
    "- action_items：task 用动宾结构写清要做的事；assignee、source_quote 必须逐字来自原文，"
    "原文没点名负责人就写 JSON 的 null（不要写字符串「null」「无」「未指定」）；"
    "deadline 统一 YYYY-MM-DD，原文只给月-日时写成当年日期，只有相对时间就原样写；\n"
    "- open_questions：写「什么没定」或「下次要接着问什么」，不要写成待办；\n"
    "- 所有字段都必须来自会议内容，禁止套用说明文字、禁止臆造数字与人名；"
    "某个维度原文没有就输出空数组。"
    "\n【判定规则】\n"
    "action_items 只收明确的执行性语句，纯讨论不算；同一件事只保留一条；"
    "priority 按 今天/明天要做=high、本周内=medium、下周及以后=low 判定。"
)


def _summary_system_with_date(meeting_date: str) -> str:
    if not meeting_date:
        return _SUMMARY_SYSTEM
    return (
        f"{_SUMMARY_SYSTEM}\n【时间基准】会议日期是 {meeting_date}，"
        "把「周五」「月底」等相对时间换算成具体日期时以此为准；"
        "原文只给月-日时补全为该年份。"
    )

# 简短摘要（task=brief）：正文输出
def _brief_system(style: str) -> str:
    system = (
        "你是会议助理，负责给出会议内容的简短摘要。"
        "用 3-5 句话概括当前进展，覆盖已完成讨论、当前结论与下一步方向；"
        "不展开细节，不编造。"
    )
    if style:
        system += f"风格要求：{style}。"
    system += "直接输出正文，不要输出 JSON。"
    return system


# 修正口误（task=polish）：严格 JSON diff，由用户逐条确认
_POLISH_SYSTEM = (
    "你是 ASR 转写文本校对助手。请从会议转写文本中识别可能的口误、语音识别错误和不通顺之处。"
    "严格输出 JSON 数组，不要输出 JSON 以外的任何文字，不要输出 markdown 代码块标记，每条格式："
    '[{"location": "该句开头的前 10 个字（仅用于定位展示）", "original": "原文片段", '
    '"suggested": "建议改成的内容", "reason": "修改理由（一句话）", '
    '"confidence": "high/medium/low"}]'
    "规则：只改明显的口误、语音识别错误、同音错字；不要润色文风、不要改语义；"
    "每条修改保持在原文同一行内，不要引入换行；"
    "不确定的不要提，宁可少改不要错改；完全通顺的段落不要动；"
    "没有可修改之处就输出空数组 []。"
)


def build_organize(context: dict) -> list[dict[str, str]]:
    task = context.get("task", "organize")
    joined = "\n\n".join(context.get("record_transcripts", []))
    style = context.get("style", "")
    instruction = (context.get("instruction") or "").strip()
    meeting_date = str(context.get("meeting_date") or "").strip()

    if task == "summary":
        system = _summary_system_with_date(meeting_date)
    elif task == "brief":
        system = _brief_system(style)
    elif task == "polish":
        system = _POLISH_SYSTEM
    else:
        system = _organize_system(style)

    user = f"会议内容：\n{joined}"
    if instruction:
        user += f"\n\n用户补充要求：{instruction}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
