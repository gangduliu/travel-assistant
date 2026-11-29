import json
import re
from config import MODEL_ID, client


def extract_todo_list(raw_text: str) -> list[str]:
    text = (raw_text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()

    try:
        data = json.loads(text)
        raw_list = data.get("todos", data) if isinstance(data, dict) else data
        if isinstance(raw_list, list):
            return [str(x).strip() for x in raw_list if str(x).strip()]
    except Exception:
        pass

    lines = []
    for line in text.splitlines():
        cleaned = re.sub(r"^[-*•\d.\s\[\]]+", "", line).strip()
        if cleaned:
            lines.append(cleaned)
    return lines


def preview_todos_from_trip(segments, todos, current_preview):
    todos = list(todos or [])
    segs = segments or []
    has_segments = len(segs) > 0
    has_todos = len(todos) > 0

    if not has_segments and not has_todos:
        return (
            current_preview or "",
            "⚠️ 请先加入至少一段行程（或先添加几条基础待办）再生成预览。",
        )

    system_prompt = (
        "你是专注的【旅途待办规划助手】。"
        "请结合用户的多段旅行行程（每段的出发地、目的地、起止日期与天数）以及当前已有的待办事项，"
        "智能补全遗漏的跨城/分段行前准备或旅途执行待办。"
        "只输出合法 JSON，格式严格为：{\"todos\": [\"待办1\", \"待办2\"]}"
        "每条待办简明具体、可直接执行，不要包含编号前缀。"
    )

    existing_tasks = [t[1] for t in todos if len(t) > 1]
    user_prompt = (
        f"多段行程信息：{segs}\n"
        f"当前已有待办：{existing_tasks}\n"
        "请根据各段路线衔接、出行日期/天数及已有待办的覆盖情况，生成 4~6 条最有价值的补充待办（不要与已有待办重复）。"
    )

    try:
        res = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            max_tokens=1024,
            temperature=0.3,
        )
        new_tasks = extract_todo_list(res.choices[0].message.content) # type: ignore
    except Exception as e:
        return current_preview or "", f"⚠️ 生成待办预览失败：{e}"

    existing_set = {str(row[1]).strip() for row in todos if len(row) > 1}
    filtered = [task for task in new_tasks if task not in existing_set]

    if not filtered:
        return current_preview or "", "ℹ️ 现有待办已较完整，未生成新的不重复待办。"

    preview_text = "\n".join(filtered)
    return preview_text, f"📝 已生成 **{len(filtered)}** 条待办预览，可在下方修改或删减后点击“确认追加”。"