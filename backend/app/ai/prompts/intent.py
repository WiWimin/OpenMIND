from __future__ import annotations

from app.schemas.agent import AgentIntent


def build_intent(context: dict) -> list[dict[str, str]]:
    """意图路由：把用户一句话映射到受控意图白名单（只输出 JSON）。

    评测结论（2026-12 两页 400 问实测）：只罗列枚举名会让模型把「某天是哪天」
    这类内容提问误判为 knowledge_search / help，进而在错误的数据范围里拒答。
    因此这里给每个意图一句定义 + 判别口径，并显式区分「提问」与「下指令」。
    """
    message = context.get("message", "")
    scene = context.get("scene", "minutes")
    meeting_state = context.get("meeting_state", "")
    intents = ", ".join(intent.value for intent in AgentIntent)
    system = (
        "你是会议助理的意图路由器。把用户消息归到下列意图之一（只输出 JSON）：\n"
        f"{intents}\n"
        "\n"
        "【意图定义】\n"
        "- chat：就本场会议的资料/记录提问或闲聊。凡是问事实、数字、时间、结论、"
        "责任人、进度、风险、原文、谁说了什么，一律 chat；\n"
        "- knowledge_search：只在用户明确提到「我的知识库 / 个人资料库 / 我的文档」"
        "并要求检索时使用；用户没说知识库时绝不能用；\n"
        "- minutes_generate：明确要求「生成/写/输出会议纪要」；\n"
        "- organize：明确要求「整理/润色/精简会议记录」；\n"
        "- action_items_extract：明确要求「提取/整理成待办、行动项清单」；\n"
        "- issues_extract：明确要求「提取未解决问题/风险清单」；\n"
        "- prepare：明确要求「生成会前准备/准备稿」；\n"
        "- brief：明确要求「生成会前速览/资料摘要」；\n"
        "- web_search：明确要求「联网/上网查外部信息」；\n"
        "- build_file：明确要求「导出/生成可交付文件」；\n"
        "- transcribe：明确要求「转写录音」；\n"
        "- help：只用于「你能做什么 / 怎么用 / 使用说明」这类功能询问；\n"
        "- clarify：消息过短且没有可判断的对象（如「帮我处理一下」）。\n"
        "\n"
        "【判别规则】\n"
        "1. 先判断是「提问」还是「下指令」：带谁/哪/多少/几/什么时候/为什么/是否/"
        "吗/呢/怎么，且没有明确产出动作的，是提问 → chat；\n"
        "2. 只有出现「生成/写/整理/提取/导出/做成/起草/总结成」这类产出动作，"
        "才进入对应的生成类意图；\n"
        "3. 问「有哪些风险/还有什么没定」仍是提问 → chat，不要当成 issues_extract；\n"
        "4. 页面场景只作弱先验，不得覆盖用户明确表达；\n"
        "5. 不确定时选 chat，宁可回答错也不要走错通道；\n"
        "6. slots 只放用户明确提到的信息，不得编造会议事实。\n"
        "\n"
        "【输出格式】\n"
        '{"intent": "<白名单值>", "confidence": 0.0-1.0, "slots": {}, '
        '"needs_clarification": false, "clarification_question": ""}\n'
        "只输出 JSON，不要 markdown 代码块或额外文字。"
    )
    user = (
        f"页面场景：{scene}\n"
        f"会议状态：{meeting_state or '未知'}\n"
        f"用户消息：{message}"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
