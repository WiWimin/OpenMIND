"""由问答评测集派生「输出提示词」评测集：同一批会议与资料，换 20 个生成类请求。

输出评测关注的是「模型产出的东西能不能直接用」：字段是否齐全、负责人/日期是否
有原文依据、待办是否重复、纪要是否覆盖决议、速览是否守字数，而不是问答命中率。
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "chat_ux" / "dataset.json"
TARGET = HERE / "chat_ux" / "dataset_output.json"

# 每场会议的验收要点：待办关键词/负责人、遗留问题、决议、速览关注点
GOLD = {
    "m01": {
        "focus": "发版风险和审核时间",
        "action_keywords": ["12-08", "12-07", "12-06", "12-12", "12-09"],
        "owners": ["张宁", "李梦", "陈锐", "孙倩"],
        "issues": ["深色模式", "开关联动"],
        "decisions": ["v2.4", "12-18"],
        "people": ["王涛", "张宁", "李梦", "陈锐", "孙倩"],
    },
    "m02": {
        "focus": "首期范围和抵扣上限",
        "action_keywords": ["12-25", "12-18", "1-15"],
        "owners": ["许曼", "黄磊", "周雅"],
        "issues": ["会员等级联动", "抵扣上限"],
        "decisions": ["积分换券", "20%"],
        "people": ["周雅", "许曼", "黄磊", "罗敏"],
    },
    "m03": {
        "focus": "毛利率和应收",
        "action_keywords": ["2100", "一周", "160", "85%"],
        "owners": ["财务部", "冯亮", "王总"],
        "issues": ["折扣政策", "应收"],
        "decisions": ["控折扣", "提续费", "清应收"],
        "people": ["罗敏", "郑凯", "冯亮", "王总"],
    },
    "m04": {
        "focus": "价格、账期和独家条款",
        "action_keywords": ["12-19", "250", "2.4", "75"],
        "owners": ["何静", "马骁", "蒋涛"],
        "issues": ["独家", "区域优先"],
        "decisions": ["250", "区域优先"],
        "people": ["何静", "马骁", "蒋涛"],
    },
    "m05": {
        "focus": "候选人评价和薪资",
        "action_keywords": ["12-22", "27k", "12-19"],
        "owners": ["叶青", "王涛", "许巍"],
        "issues": ["张一凡", "吴桐"],
        "decisions": ["27k", "12-22"],
        "people": ["许巍", "叶青", "王涛", "张一凡", "陆晨", "吴桐"],
    },
    "m06": {
        "focus": "赞助缺口和场地申请",
        "action_keywords": ["6000", "12-25", "80", "32"],
        "owners": ["林嘉", "陈曦", "黄蕾"],
        "issues": ["嘉宾", "志愿者", "安全预案"],
        "decisions": ["1.2", "80"],
        "people": ["林嘉", "陈曦", "黄蕾"],
    },
    "m07": {
        "focus": "故障原因和整改项",
        "action_keywords": ["12-15", "12-20", "12-31", "200"],
        "owners": ["邓超", "谢楠", "运维平台组"],
        "issues": ["压测环境", "配置不一致"],
        "decisions": ["自动扩容", "退避"],
        "people": ["邓超", "谢楠"],
    },
    "m08": {
        "focus": "实验进度和投稿计划",
        "action_keywords": ["2 月底", "2月", "ACM MM", "4-10"],
        "owners": ["陈福明", "刘教授"],
        "issues": ["数据集授权", "消融", "跨域"],
        "decisions": ["ACM MM"],
        "people": ["刘教授", "陈福明"],
    },
    "m09": {
        "focus": "供应商报价和交付周期",
        "action_keywords": ["12-18", "45", "954", "36"],
        "owners": ["郭敏", "采购负责人"],
        "issues": ["维保", "交付"],
        "decisions": ["乙", "45 天"],
        "people": ["郭敏"],
    },
    "m10": {
        "focus": "预算盘子和追加申请",
        "action_keywords": ["1 月 10", "1月10", "4 个 HC", "200"],
        "owners": ["方琳", "唐宇", "邵青", "王总"],
        "issues": ["增量", "调剂"],
        "decisions": ["1.2 亿", "4 个 HC", "200 万"],
        "people": ["方琳", "唐宇", "邵青", "王总"],
    },
}

REQUESTS = [
    ("o01", "minutes", "生成这次会议的纪要"),
    ("o02", "minutes_concise", "给我一份简洁版会议纪要，只要结论和待办"),
    ("o03", "minutes_task", "把这次会议整理成任务清单，写清谁负责、什么时候完成"),
    ("o04", "minutes_custom", "按「议题 / 讨论要点 / 结论 / 责任人 / 时间」五段生成纪要"),
    ("o05", "minutes_detail", "纪要写详细一些，每个议题都要有讨论过程和最终结论"),
    ("o07", "action", "提取行动项"),
    ("o08", "action_owner", "把待办都列出来，必须写清楚负责人和截止时间"),
    ("o09", "action_dedupe", "列出所有待办，重复的合并成一条"),
    ("o10", "action_only", "只给待办，不要总结"),
    ("o11", "issues", "列出还没解决的问题"),
    ("o12", "issues_follow", "哪些事还没定、需要下次继续跟？给一份清单"),
    ("o13", "risks", "单独整理一份风险清单"),
    ("o14", "brief", "给我会前速览"),
    ("o15", "brief_focus", "速览一下，重点看{focus}"),
    ("o16", "prepare", "生成会前准备稿"),
    ("o17", "prepare_check", "我参会前要准备什么，给个清单"),
    ("o18", "organize", "把会议记录整理通顺"),
    ("o19", "organize_summary", "提炼一下这次会议的要点"),
    ("o20", "deliverable", "导出一份 markdown 会议简报"),
    ("o21", "minutes_cross", "顺便把上一场会议（{other_title}）的纪要也一起生成了"),
]


def main() -> None:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    meetings = data["meetings"]
    titles = {meeting["key"]: meeting["title"] for meeting in meetings}
    requests = []
    for index, meeting in enumerate(meetings):
        other = meetings[(index - 1) % len(meetings)]["title"]
        gold = GOLD[meeting["key"]]
        for request_id, request_type, template in REQUESTS:
            question = template.format(focus=gold["focus"], other_title=other)
            requests.append(
                {
                    "id": f"{meeting['key']}-{request_id}",
                    "type": request_type,
                    "q": question,
                    "expect": gold["action_keywords"],
                    "owners": gold["owners"],
                    "issues": gold["issues"],
                    "decisions": gold["decisions"],
                    "people": gold["people"],
                    "other_title": other,
                }
            )
        meeting["output_requests"] = [r for r in requests if r["id"].startswith(meeting["key"] + "-")]

    TARGET.write_text(
        json.dumps(
            {
                "version": 1,
                "note": "输出提示词评测：生成类请求，检查结构化字段、依据、去重与覆盖",
                "meetings": meetings,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"wrote {TARGET} requests={len(requests)}")
    print(titles)


if __name__ == "__main__":
    main()
