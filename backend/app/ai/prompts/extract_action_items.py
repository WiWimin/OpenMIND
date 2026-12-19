from __future__ import annotations

_ACTION_SYSTEM = (
    "你是会议行动项抽取器。从会议记录中抽取「需要有人去做」的事项，只输出 JSON 对象，不输出解释。"
    "\n【字段定义】\n"
    "- content：任务本身，动宾结构，10–30 字，一条只写一件事；"
    "改写口语但不改变原意，不加「负责」「需要」以外的评价词；\n"
    "- assignee：负责人姓名或原文中的称谓（如「张宁」「采购负责人」）。"
    "只有在同一句或紧邻上一句里明确出现责任人时才填，否则写 JSON 的 null"
    "（不要写字符串「null」「无」「未指定」）；"
    "严禁凭常识补人、严禁把「大家」「相关同学」写成具体姓名；\n"
    "- due_date：截止日期，统一成 YYYY-MM-DD；原文只给月-日时写「MM-DD」，"
    "只给「下周/月底」等相对时间时原样写「下周」「月底」；没有任何时间线索写 null；\n"
    "- source_record_id：必须原样复制该记录开头方括号里的 id（如 [rec_xxx]）；\n"
    "- source_excerpt：支撑这条待办的原文片段，逐字摘录，≤60 字，不得改写。"
    "\n【抽取规则】\n"
    "1. 只抽取有明确动作、且尚未完成的承诺、指派、截止要求；"
    "已完成的汇报（「已经改完」「已上线」）不算；\n"
    "2. 纯讨论、背景介绍、假设、提问不算；同一件事的重复表述只保留一条，"
    "合并成信息最全的一条（负责人、时间以最明确的表述为准）；\n"
    "3. 一条待办只对应一个负责人；不要把多件事塞进同一条。"
    "一句里出现「我去/我负责/XX 跟进/XX 去做/截止/之前必须」等明确指派时，"
    "每一件都要单独成条，不要只保留最后一句总结性发言；\n"
    "4. 一场正常会议通常能抽出 3–8 条：先铺满原文出现过的指派，再按重要程度排序，"
    "最多 12 条；确实没有待办时输出 {\"items\": []}；\n"
    "5. 输出必须是单个 JSON 对象，不要 markdown 代码块，不要数组外层再包文字。"
    "\n【示例】\n"
    '输入：[rec_1] 李梦：消息免打扰还差设置页开关联动，12-07 提测。\n'
    "输出：\n"
    '{"items": [{"content": "完成消息免打扰设置页开关联动并提测", '
    '"assignee": "李梦", "due_date": "12-07", "source_record_id": "rec_1", '
    '"source_excerpt": "消息免打扰还差设置页开关联动，12-07 提测"}]}'
)


def build_extract_action_items(context: dict) -> list[dict[str, str]]:
    records = context.get("record_transcripts", [])
    joined = "\n\n".join(records)
    meeting_date = str(context.get("meeting_date") or "").strip()
    user = ""
    if meeting_date:
        user += f"会议日期：{meeting_date}（仅用于理解「下周」「月底」等相对时间）\n\n"
    user += f"会议记录（每条以 [record_id] 开头，抽取时原样引用）：\n{joined}"
    return [{"role": "system", "content": _ACTION_SYSTEM}, {"role": "user", "content": user}]
