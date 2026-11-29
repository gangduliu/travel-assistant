from datetime import datetime
import json
import os
import re
import gradio as gr
import pandas as pd
from openai import OpenAI

# ==========================================
# 1. 模型与客户端配置
# ==========================================
API_KEY = (
    os.environ.get("GROQ_API_KEY")
    or os.environ.get("OPENROUTER_API_KEY")
    or os.environ.get("OPENAI_API_KEY")
    or "ollama"
)
BASE_URL = os.environ.get("LLM_BASE_URL") or "https://api.groq.com/openai/v1"
MODEL_ID = os.environ.get("LLM_MODEL_ID") or "openai/gpt-oss-120b"

client = OpenAI(
    base_url=BASE_URL,
    api_key=API_KEY,
)

# ==========================================
# 2. 日期解析与多段行程管理逻辑
# ==========================================
def _parse_date(val):
    if not val:
        return None
    text = str(val).strip()[:10]
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _next_segment_defaults(segments: list[dict]) -> tuple[str, str | None]:
    """根据最后一段行程，返回下一段的默认出发地与默认开始日期。"""
    if not segments:
        return "", None
    last = segments[-1]
    next_origin = ""
    raw_dest = (last.get("destination") or "").strip()
    if raw_dest and raw_dest != "未填目的地":
        next_origin = raw_dest

    next_start = last.get("end_date") or last.get("start_date") or None
    return next_origin, next_start


def _segments_to_df(segments: list[dict]) -> pd.DataFrame:
    rows = []
    for idx, seg in enumerate(segments or [], start=1):
        rows.append([
            f"第 {idx} 段",
            seg.get("origin", ""),
            seg.get("destination", ""),
            seg.get("start_date") or "-",
            seg.get("end_date") or "-",
            f"{seg['days']} 天" if seg.get("days") else "待定",
        ])
    return pd.DataFrame(
        rows,
        columns=["段号", "出发地", "目的地", "开始日期", "结束日期", "天数"],
    )


def _format_segments_summary(segments: list[dict]) -> str:
    if not segments:
        return "📍 尚未添加行程段，请在上方录入出发地、目的地与起止日期后点击“＋ 加入行程段”。"

    route_parts = []
    total_days = 0
    has_days = False
    for seg in segments:
        o = seg.get("origin") or "未填"
        d = seg.get("destination") or "未填"
        route_parts.append(f"{o}→{d}")
        if isinstance(seg.get("days"), int):
            total_days += seg["days"]
            has_days = True

    route_str = " ｜ ".join(route_parts)
    days_str = f"累计 **{total_days}** 天" if has_days else "天数待定"
    return f"🗺️ 共 **{len(segments)}** 段行程（{days_str}）：**{route_str}**"


def add_trip_segment(origin, destination, start_date, end_date, segments):
    segments = [dict(s) for s in (segments or [])]
    o = (origin or "").strip()
    d = (destination or "").strip()
    s_dt = _parse_date(start_date)
    e_dt = _parse_date(end_date)

    next_o, next_s = _next_segment_defaults(segments)

    if not o and not d:
        return (
            segments,
            _segments_to_df(segments),
            _format_segments_summary(segments),
            origin,
            destination,
            start_date,
            end_date,
            "⚠️ 请至少填写出发地或目的地。",
        )

    if s_dt and e_dt and e_dt <= s_dt:
        return (
            segments,
            _segments_to_df(segments),
            _format_segments_summary(segments),
            origin,
            destination,
            start_date,
            end_date,
            f"⚠️ 结束日期（{e_dt}）必须晚于开始日期（{s_dt}），请重新选择。",
        )

    days = (e_dt - s_dt).days if (s_dt and e_dt) else None
    new_seg = {
        "origin": o or "未填出发地",
        "destination": d or "未填目的地",
        "start_date": s_dt.isoformat() if s_dt else "",
        "end_date": e_dt.isoformat() if e_dt else "",
        "days": days,
    }
    segments.append(new_seg)

    updated_next_o, updated_next_s = _next_segment_defaults(segments)
    return (
        segments,
        _segments_to_df(segments),
        _format_segments_summary(segments),
        updated_next_o,
        "",
        updated_next_s,
        None,
        f"✅ 已加入第 {len(segments)} 段行程：{new_seg['origin']} → {new_seg['destination']}。",
    )


def delete_trip_segment(seg_index_str, segments):
    segments = [dict(s) for s in (segments or [])]
    next_o, next_s = _next_segment_defaults(segments)
    if not segments:
        return (
            segments,
            _segments_to_df(segments),
            _format_segments_summary(segments),
            next_o,
            next_s,
            "ℹ️ 当前没有可删除的行程段。",
        )

    match = re.search(r"\d+", str(seg_index_str or ""))
    if not match:
        return (
            segments,
            _segments_to_df(segments),
            _format_segments_summary(segments),
            next_o,
            next_s,
            "⚠️ 请输入要删除的段号（例如：1）。",
        )

    idx = int(match.group()) - 1
    if idx < 0 or idx >= len(segments):
        return (
            segments,
            _segments_to_df(segments),
            _format_segments_summary(segments),
            next_o,
            next_s,
            f"⚠️ 段号超出范围，当前共有 {len(segments)} 段行程。",
        )

    removed = segments.pop(idx)
    updated_next_o, updated_next_s = _next_segment_defaults(segments)
    return (
        segments,
        _segments_to_df(segments),
        _format_segments_summary(segments),
        updated_next_o,
        updated_next_s,
        f"🗑️ 已删除第 {idx + 1} 段行程（{removed['origin']} → {removed['destination']}）。",
    )


def clear_trip_segments(segments):
    count = len(segments or [])
    msg = f"🧹 已清空全部 {count} 段行程。" if count else "ℹ️ 当前行程段已为空。"
    return [], _segments_to_df([]), _format_segments_summary([]), "", None, msg


# ==========================================
# 3. 待办逻辑
# ==========================================
def _format_progress_text(todos: list) -> str:
    todos = todos or []
    total = len(todos)
    done = sum(1 for row in todos if len(row) > 0 and bool(row[0]))
    pct = int((done / total) * 100) if total > 0 else 0
    return f"**完成进度**：{done} / {total}（{pct}%）"


def add_todo(task, todos):
    todos = list(todos or [])
    if task and task.strip():
        todos.append([False, task.strip()])
    return todos, pd.DataFrame(todos, columns=["完成", "待办"]), "", _format_progress_text(todos)


def sync_todos_from_df(df_value, todos):
    if df_value is not None and not df_value.empty:
        synced = []
        for row in df_value.values.tolist():
            done = bool(row[0]) if len(row) > 0 else False
            text = str(row[1]).strip() if len(row) > 1 else ""
            if text:
                synced.append([done, text])
        return synced, _format_progress_text(synced)
    current = list(todos or [])
    return current, _format_progress_text(current)


def clear_completed_todos(todos):
    before = len(todos or [])
    remaining = [row for row in (todos or []) if not (len(row) > 0 and bool(row[0]))]
    removed = before - len(remaining)
    msg = f"🧹 已清理 {removed} 条已完成待办。" if removed else "ℹ️ 暂无已勾选的待办。"
    return remaining, pd.DataFrame(remaining, columns=["完成", "待办"]), _format_progress_text(remaining), msg


def clear_all_todos(todos):
    count = len(todos or [])
    empty_df = pd.DataFrame([], columns=["完成", "待办"])
    msg = f"🗑️ 已清空全部 {count} 条待办，可开始规划新旅程。" if count else "ℹ️ 当前待办清单已为空。"
    return [], empty_df, _format_progress_text([]), msg


# ==========================================
# 4. AI 生成待办预览 + 确认追加到表格
# ==========================================
def _extract_todo_list(raw_text: str) -> list[str]:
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
        new_tasks = _extract_todo_list(res.choices[0].message.content)
    except Exception as e:
        return current_preview or "", f"⚠️ 生成待办预览失败：{e}"

    existing_set = {str(row[1]).strip() for row in todos if len(row) > 1}
    filtered = [task for task in new_tasks if task not in existing_set]

    if not filtered:
        return current_preview or "", "ℹ️ 现有待办已较完整，未生成新的不重复待办。"

    preview_text = "\n".join(filtered)
    return preview_text, f"📝 已生成 **{len(filtered)}** 条待办预览，可在下方修改或删减后点击“确认追加”。"


def confirm_add_preview_todos(preview_text, todos):
    todos = list(todos or [])
    raw_lines = [line.strip() for line in (preview_text or "").splitlines()]
    candidates = []
    for line in raw_lines:
        cleaned = re.sub(r"^[-*•\d.\s\[\]]+", "", line).strip()
        if cleaned:
            candidates.append(cleaned)

    if not candidates:
        return (
            todos,
            pd.DataFrame(todos, columns=["完成", "待办"]),
            _format_progress_text(todos),
            preview_text or "",
            "⚠️ 预览框中没有可追加的待办内容。",
        )

    existing_set = {str(row[1]).strip() for row in todos if len(row) > 1}
    added_count = 0
    for task in candidates:
        if task not in existing_set:
            todos.append([False, task])
            existing_set.add(task)
            added_count += 1

    df = pd.DataFrame(todos, columns=["完成", "待办"])
    status = (
        f"✅ 已确认追加 **{added_count}** 条待办到表格。"
        if added_count
        else "ℹ️ 预览中的待办均已存在于当前表格中，未重复追加。"
    )
    return todos, df, _format_progress_text(todos), "", status


# ==========================================
# 5. Gradio 界面布局与事件绑定
# ==========================================
with gr.Blocks(title="旅行助手") as demo:
    trip_segments_state = gr.State([])
    todos_state = gr.State([])

    gr.Markdown("## 旅行助手\n支持多段行程自动衔接出发地与开始日期，一键生成待办预览，确认后再追加到表格。")

    with gr.Row():
        with gr.Column():
            gr.Markdown("### 🗺️ 旅行基本信息")
            with gr.Row():
                origin_in = gr.Textbox(label="出发地", placeholder="例如：深圳")
                dest_in = gr.Textbox(label="目的地", placeholder="例如：曼谷")
            with gr.Row():
                start_date_in = gr.DateTime(
                    label="开始日期",
                    include_time=False,
                    type="string",
                )
                end_date_in = gr.DateTime(
                    label="结束日期",
                    include_time=False,
                    type="string",
                )
            add_seg_btn = gr.Button("＋ 加入行程段", variant="secondary")
            seg_status = gr.Markdown()
            segments_summary = gr.Markdown(_format_segments_summary([]))
            segments_df = gr.Dataframe(
                value=_segments_to_df([]),
                headers=["段号", "出发地", "目的地", "开始日期", "结束日期", "天数"],
                interactive=False,
                wrap=True,
            )
            with gr.Row():
                del_seg_in = gr.Textbox(
                    label="删除段号",
                    placeholder="输入段号，如 1",
                    scale=2,
                )
                del_seg_btn = gr.Button("删除该段", variant="secondary", scale=1)
                clear_seg_btn = gr.Button("清空行程段", variant="secondary", scale=1)

        with gr.Column():
            gr.Markdown("### ✅ 旅途待办事项")
            with gr.Row():
                todo_in = gr.Textbox(label="新增待办", placeholder="例如：确认签证与酒店预订", scale=3)
                add_todo_btn = gr.Button("＋ 添加", variant="secondary", scale=1)

            auto_todo_btn = gr.Button("✨ 自动生成待办预览", variant="primary")
            todo_preview = gr.Textbox(
                label="待办生成预览（可编辑，每行一条）",
                placeholder="点击上方“自动生成待办预览”后，生成的待办会显示在这里，可修改或删除不需要的行...",
                lines=5,
                interactive=True,
            )
            with gr.Row():
                confirm_todo_btn = gr.Button("确认追加到表格", variant="primary", scale=2)
                clear_done_btn = gr.Button("清理已完成", variant="secondary", scale=1)
                clear_all_btn = gr.Button("清空全部待办", variant="secondary", scale=1)
            
            progress_md = gr.Markdown(_format_progress_text([]))
            todo_status = gr.Markdown()
            todo_df = gr.Dataframe(
                value=pd.DataFrame([], columns=["完成", "待办"]),
                headers=["完成", "待办"],
                datatype=["bool", "str"],
                interactive=True,
                wrap=True,
            )

    add_seg_btn.click(
        add_trip_segment,
        [origin_in, dest_in, start_date_in, end_date_in, trip_segments_state],
        [
            trip_segments_state,
            segments_df,
            segments_summary,
            origin_in,
            dest_in,
            start_date_in,
            end_date_in,
            seg_status,
        ],
    )
    del_seg_btn.click(
        delete_trip_segment,
        [del_seg_in, trip_segments_state],
        [trip_segments_state, segments_df, segments_summary, origin_in, start_date_in, seg_status],
    )
    clear_seg_btn.click(
        clear_trip_segments,
        [trip_segments_state],
        [trip_segments_state, segments_df, segments_summary, origin_in, start_date_in, seg_status],
    )

    add_todo_btn.click(
        add_todo,
        [todo_in, todos_state],
        [todos_state, todo_df, todo_in, progress_md],
    )
    todo_in.submit(
        add_todo,
        [todo_in, todos_state],
        [todos_state, todo_df, todo_in, progress_md],
    )
    todo_df.change(
        sync_todos_from_df,
        [todo_df, todos_state],
        [todos_state, progress_md],
    )
    auto_todo_btn.click(
        preview_todos_from_trip,
        [trip_segments_state, todos_state, todo_preview],
        [todo_preview, todo_status],
    )
    confirm_todo_btn.click(
        confirm_add_preview_todos,
        [todo_preview, todos_state],
        [todos_state, todo_df, progress_md, todo_preview, todo_status],
    )
    clear_done_btn.click(
        clear_completed_todos,
        [todos_state],
        [todos_state, todo_df, progress_md, todo_status],
    )
    clear_all_btn.click(
        clear_all_todos,
        [todos_state],
        [todos_state, todo_df, progress_md, todo_status],
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    demo.launch(
        server_name="0.0.0.0",
        server_port=port,
        theme=gr.themes.Default(primary_hue="teal", secondary_hue="teal"),
    )