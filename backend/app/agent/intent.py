"""后端意图路由：显式覆盖 → 规则 → LLM 兜底 → 安全回退。

设计目标（`docs/agent-framework.md 3.1`）：

- 规则层覆盖高频表达，命中即返回（p95 < 50ms，不产生模型调用）；
- 规则未命中且开关开启时，才走一次确定性 LLM 分类（温度 0、3s 超时）；
- LLM 失败/超时/输出非法一律回退 `chat`，绝不阻断对话；
- 页面场景只作为弱先验，同一句话在不同页面得到同一意图（仅澄清文案不同）。
"""

from __future__ import annotations

import logging
import re

from sqlalchemy.orm import Session

from app.ai.prompts import build_intent
from app.ai.structured import run_structured
from app.core.config import get_settings
from app.schemas.agent import AgentIntent, AgentIntentDecision, AgentScene
from app.services import ai_audit_service
from app.services.model_config_service import (
    ModelPurpose,
    build_llm_client,
    resolve_model_config,
)

logger = logging.getLogger(__name__)

# 规则顺序即优先级：更具体的意图放前面，避免被宽泛关键词抢占
_RULES: tuple[tuple[AgentIntent, re.Pattern[str]], ...] = (
    (
        AgentIntent.minutes_generate,
        re.compile(r"会议纪要|生成纪要|写纪要|纪要草稿|纪要"),
    ),
    (
        AgentIntent.action_items_extract,
        re.compile(r"待办|行动项|任务清单|提取任务|拆分任务"),
    ),
    (
        AgentIntent.issues_extract,
        re.compile(
            r"未解决问题|待确认事项|待定事项|还没定|未定事项|风险点|风险清单|"
            r"问题清单|遗留问题|没解决|未解决|待解决|尚待解决"
        ),
    ),
    (
        # 会前速览：只读本场资料的摘要卡，必须排在 prepare 之前；
        # 负向断言避免「会前准备摘要」这类旧表述被误判为速览。
        AgentIntent.brief,
        re.compile(r"(?<!准备)摘要|速览|总结一下|概括一下|总结资料|概括资料|资料总结"),
    ),
    (
        AgentIntent.prepare,
        re.compile(r"会前准备|准备稿|准备清单|生成准备|准备什么|要准备|参会前要"),
    ),
    (
        AgentIntent.organize,
        re.compile(
            r"整理记录|整理会议记录|整理.{0,4}(记录|内容|通顺)|整理一下|整理稿|"
            r"去口语|润色|精简记录|提炼.{0,12}(要点|重点)|要点提炼|提纲"
        ),
    ),
    (
        AgentIntent.knowledge_search,
        re.compile(r"个人知识库|我的知识库|知识库检索|查我的资料"),
    ),
    (
        AgentIntent.build_file,
        re.compile(
            r"生成文件|导出文件|导出.{0,8}(文档|简报|报告|纪要|清单)|写成文档|"
            r"可交付|markdown|build\s*模式",
            re.IGNORECASE,
        ),
    ),
    (
        AgentIntent.web_search,
        re.compile(r"联网|上网查|搜索一下|外部资料|最新消息|网上"),
    ),
    (
        AgentIntent.transcribe,
        re.compile(r"转写|录音转文字|识别音频|语音转文字"),
    ),
    (
        AgentIntent.help,
        re.compile(r"你能做什么|怎么用|使用说明|帮助|help", re.IGNORECASE),
    ),
    (
        AgentIntent.clarify,
        re.compile(r"^帮我(处理|看看|弄)一下[。！!]?$|^处理一下[。！!]?$"),
    ),
)

# 页面弱先验：只影响澄清文案与低置信兜底，不覆盖明确规则
_CLARIFY_BY_SCENE: dict[str, str] = {
    AgentScene.preprocess.value: "你是想生成会前准备、检索资料，还是直接提问？",
    AgentScene.asr.value: "你是想提问、转写录音，还是生成纪要？",
    AgentScene.minutes.value: "你是想生成纪要、整理记录，还是提取行动项？",
}

_INTENT_VALUES = {intent.value for intent in AgentIntent}

# 语义护栏：模型路由再准也会偶发把「内容提问」送进检索/生成通道。
# 实测（两页 400 问）knowledge_search 通道可答题误拒率 100%，help 会把
# 「最晚什么时候提审」答成功能菜单，因此对少数高风险意图加硬边界。
_KB_HINTS = ("知识库", "个人资料", "我的资料", "我的文档", "我的资料库")
_HELP_HINTS = (
    "你能做什么",
    "能做什么",
    "怎么用",
    "如何使用",
    "使用说明",
    "帮助",
    "功能",
    "help",
)
_PRODUCE_VERBS = (
    "生成",
    "写一份",
    "写个",
    "写一版",
    "整理",
    "提取",
    "导出",
    "做成",
    "汇总成",
    "拆分",
    "起草",
    "输出成",
    "转写",
)
_QUESTION_HINTS = (
    "吗",
    "呢",
    "？",
    "?",
    "谁",
    "哪",
    "多少",
    "几",
    "为什么",
    "是否",
    "是不是",
    "多久",
    "什么时候",
    "什么",
    "如何",
    "怎么",
)
_PRODUCE_INTENTS = {
    AgentIntent.minutes_generate,
    AgentIntent.organize,
    AgentIntent.action_items_extract,
    AgentIntent.issues_extract,
    AgentIntent.prepare,
    AgentIntent.brief,
}
_BRIEF_HINTS = ("资料", "材料", "文档", "附件", "速览", "摘要")
_VAGUE_PATTERN = re.compile(
    r"^(帮我)?(处理|看看|弄|搞|分析)(一下|下)?[。！!？?]*$|^(这个|那个)?怎么办[。！!？?]*$"
)


def _looks_like_question(text: str) -> bool:
    return any(hint in text for hint in _QUESTION_HINTS)


def _has_produce_verb(text: str) -> bool:
    return any(verb in text for verb in _PRODUCE_VERBS)


def _guard_decision(
    decision: AgentIntentDecision, message: str
) -> AgentIntentDecision:
    """给高风险意图加硬边界：拿不准就回到 chat，宁可回答错也不走错通道。"""
    text = message.strip()
    lowered = text.lower()
    intent = decision.intent
    downgrade = False

    if intent is AgentIntent.knowledge_search and not any(
        hint in text for hint in _KB_HINTS
    ):
        downgrade = True
    elif intent is AgentIntent.help and not any(
        hint in lowered for hint in _HELP_HINTS
    ):
        downgrade = True
    elif intent is AgentIntent.clarify and not _VAGUE_PATTERN.search(text):
        downgrade = True
    elif intent is AgentIntent.brief and not any(hint in text for hint in _BRIEF_HINTS):
        downgrade = True
    elif intent is AgentIntent.minutes_generate and not any(
        hint in text for hint in ("纪要", "稿", "文档")
    ):
        # 「总结一下这次会议的结论」不是要生成纪要文档，先直接回答；
        # 只有明确提到纪要/稿/文档才进生成流程。
        downgrade = True
    elif intent is AgentIntent.organize and not any(
        hint in text
        for hint in ("整理", "润色", "精简", "去口语", "改写", "提炼", "要点", "提纲")
    ):
        # 「总结这次谈判的结果」是提问，不是整理记录。
        downgrade = True
    elif (
        intent in _PRODUCE_INTENTS
        and any(hint in text for hint in _QUESTION_HINTS)
        and not any(verb in text for verb in _PRODUCE_VERBS)
    ):
        # 「要准备什么」「哪些还没定，给份清单」是产出指令，不是事实提问：
        # 这两类句式天然带疑问词，若一律降级会退化成「资料中没有」的拒答（实测 73 次）。
        allowed = (intent is AgentIntent.prepare and "准备" in text) or (
            intent is AgentIntent.issues_extract
            and ("清单" in text or "风险" in text)
        )
        if not allowed:
            downgrade = True

    if not downgrade:
        return decision
    return AgentIntentDecision(
        intent=AgentIntent.chat,
        confidence=min(decision.confidence, 0.6),
        source="rule",
        needs_clarification=False,
        clarification_question="",
    )



def _rule_decision(message: str, scene: str) -> AgentIntentDecision | None:
    text = message.strip()
    if not text:
        return None
    matches: list[AgentIntent] = []
    for intent, pattern in _RULES:
        if pattern.search(text):
            matches.append(intent)
    if not matches:
        return None
    # 多规则冲突：取优先级最高者，但降低置信度交给 LLM 复核
    intent = matches[0]
    confidence = 0.92 if len(matches) == 1 else 0.62
    # 「简洁版纪要，只要结论和待办」会同时命中 minutes 与 action 规则；
    # 低置信度交给 LLM 后实测被改判成 organize/chat，模板版本纪要直接丢失。
    # 只要出现「纪要/行动项/待办」这类唯一指向性词，就按最高优先级意图执行。
    if (intent is AgentIntent.minutes_generate and "纪要" in text) or (
        intent is AgentIntent.action_items_extract
        and "纪要" not in text
        and any(word in text for word in ("待办", "行动项"))
    ):
        confidence = 0.92
    decision = AgentIntentDecision(
        intent=intent,
        confidence=confidence,
        source="rule",
    )
    if intent is AgentIntent.clarify:
        decision.needs_clarification = True
        decision.clarification_question = _CLARIFY_BY_SCENE.get(
            scene, "能再具体说明一下你想做什么吗？"
        )
    return decision


def _llm_decision(
    db: Session, *, user_id: str, message: str, scene: str, meeting_state: str
) -> AgentIntentDecision | None:
    settings = get_settings()
    if not settings.agent_intent_llm_enabled:
        return None
    try:
        config = resolve_model_config(
            db, user_id, purpose=ModelPurpose.chat
        )
        client = build_llm_client(config)
        with ai_audit_service.audit_call(
            db,
            user_id=user_id,
            scene="intent_router",
            model=config.llm_model,
            provider="",
        ):
            decision = run_structured(
                lambda messages: client.chat_json(
                    messages,
                    schema=AgentIntentDecision,
                    scene="intent_router",
                    # 配置覆盖场景默认超时；路由是对话前置，必须快进快出
                    timeout_s=settings.agent_intent_llm_timeout_s,
                ),
                build_intent(
                    {
                        "message": message,
                        "scene": scene,
                        "meeting_state": meeting_state,
                    }
                ),
                AgentIntentDecision,
                scene="intent_router",
                on_failure="degrade",
            )
    except Exception as exc:  # noqa: BLE001 — 路由失败绝不阻断对话
        logger.warning("意图路由 LLM 兜底失败，回退 chat：%s", type(exc).__name__)
        return None
    if decision is None or decision.intent.value not in _INTENT_VALUES:
        return None
    decision.source = "llm"
    decision.confidence = max(0.0, min(1.0, decision.confidence))
    if decision.needs_clarification and not decision.clarification_question:
        decision.clarification_question = _CLARIFY_BY_SCENE.get(
            scene, "能再具体说明一下你想做什么吗？"
        )
    # 低置信度但模型给出明确意图时仍采用，避免无意义澄清
    return decision


def classify(
    db: Session,
    *,
    user_id: str,
    message: str,
    scene: str = AgentScene.minutes.value,
    meeting_state: str = "",
    explicit: AgentIntent | None = None,
) -> AgentIntentDecision:
    """三级路由入口：显式 → 规则 → LLM → 回退 chat。"""
    if explicit is not None:
        return AgentIntentDecision(intent=explicit, confidence=1.0, source="explicit")

    rule = _rule_decision(message, scene)
    if rule is not None and rule.confidence >= 0.8:
        return _guard_decision(rule, message)

    # 明确的「提问 + 无产出动作」直接判 chat：省掉一次路由模型调用（约 2s），
    # 也避免模型把事实提问误送进检索/生成通道（实测主要误判来源）。
    if _looks_like_question(message) and not _has_produce_verb(message):
        return AgentIntentDecision(
            intent=AgentIntent.chat, confidence=0.55, source="fallback"
        )

    llm = _llm_decision(
        db, user_id=user_id, message=message, scene=scene, meeting_state=meeting_state
    )
    if llm is not None:
        return _guard_decision(llm, message)

    if rule is not None:
        return _guard_decision(rule, message)

    # 规则与 LLM 均未命中：普通对话是最安全的默认
    return AgentIntentDecision(intent=AgentIntent.chat, confidence=0.4, source="fallback")
