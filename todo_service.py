import re
import pandas as pd


def format_progress_text(todos: list) -> str:
    todos = todos or []
    total = len(todos)
    done = sum(1 for row in todos if len(row) > 0 and bool(row[0]))
    pct = int((done / total) * 100) if total > 0 else 0
    return f"**Completion Progress**：{done} / {total}（{pct}%）"


def add_todo(task, todos):
    todos = list(todos or [])
    if task and task.strip():
        todos.append([False, task.strip()])
    return todos, pd.DataFrame(todos, columns=["Completed", "To-Do"]), "", format_progress_text(todos)


def sync_todos_from_df(df_value, todos):
    if df_value is not None and not df_value.empty:
        synced = []
        for row in df_value.values.tolist():
            done = bool(row[0]) if len(row) > 0 else False
            text = str(row[1]).strip() if len(row) > 1 else ""
            if text:
                synced.append([done, text])
        return synced, format_progress_text(synced)
    current = list(todos or [])
    return current, format_progress_text(current)


def clear_completed_todos(todos):
    before = len(todos or [])
    remaining = [row for row in (todos or []) if not (len(row) > 0 and bool(row[0]))]
    removed = before - len(remaining)
    msg = f"🧹 已清理 {removed} 条已完成待办。" if removed else "ℹ️ 暂无已勾选的待办。"
    return remaining, pd.DataFrame(remaining, columns=["完成", "待办"]), format_progress_text(remaining), msg


def clear_all_todos(todos):
    count = len(todos or [])
    empty_df = pd.DataFrame([], columns=["完成", "待办"])
    msg = f"🗑️ 已清空全部 {count} 条待办，可开始规划新旅程。" if count else "ℹ️ 当前待办清单已为空。"
    return [], empty_df, format_progress_text([]), msg


def append_unique_todos(candidates: list[str], todos: list) -> tuple[list, int]:
    todos = list(todos or [])
    existing_set = {str(row[1]).strip() for row in todos if len(row) > 1}
    added_count = 0
    for task in candidates:
        cleaned = re.sub(r"^[-*•\d.\s\[\]]+", "", str(task or "")).strip()
        if cleaned and cleaned not in existing_set:
            todos.append([False, cleaned])
            existing_set.add(cleaned)
            added_count += 1
    return todos, added_count


def confirm_add_preview_todos(preview_text, todos):
    todos = list(todos or [])
    raw_lines = [line.strip() for line in (preview_text or "").splitlines() if line.strip()]
    if not raw_lines:
        return (
            todos,
            pd.DataFrame(todos, columns=["完成", "待办"]),
            format_progress_text(todos),
            preview_text or "",
            "⚠️ 预览框中没有可追加的待办内容。",
        )

    updated_todos, added_count = append_unique_todos(raw_lines, todos)
    df = pd.DataFrame(updated_todos, columns=["完成", "待办"])
    status = (
        f"✅ 已确认追加 **{added_count}** 条待办到表格。"
        if added_count
        else "ℹ️ 预览中的待办均已存在于当前表格中，未重复追加。"
    )
    return updated_todos, df, format_progress_text(updated_todos), "", status