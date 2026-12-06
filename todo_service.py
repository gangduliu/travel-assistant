import re
import pandas as pd


def format_progress_text(todos: list) -> str:
    todos = todos or []
    total = len(todos)
    done = sum(1 for row in todos if len(row) > 0 and bool(row[0]))
    pct = int((done / total) * 100) if total > 0 else 0
    return f"**Completion Progress**: {done} / {total} ({pct}%)"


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
    msg = (
        f"🧹 Cleared {removed} completed to-do item(s)."
        if removed
        else "ℹ️ No completed to-do items to clear."
    )
    return remaining, pd.DataFrame(remaining, columns=["Completed", "To-Do"]), format_progress_text(remaining), msg


def clear_all_todos(todos):
    count = len(todos or [])
    empty_df = pd.DataFrame([], columns=["Completed", "To-Do"])
    msg = (
        f"🗑️ Cleared all {count} to-do item(s). Ready to plan a new trip."
        if count
        else "ℹ️ To-do list is already empty."
    )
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
            pd.DataFrame(todos, columns=["Completed", "To-Do"]),
            format_progress_text(todos),
            preview_text or "",
            "⚠️ No to-do items in the preview box to add.",
        )

    updated_todos, added_count = append_unique_todos(raw_lines, todos)
    df = pd.DataFrame(updated_todos, columns=["Completed", "To-Do"])
    status = (
        f"✅ Added **{added_count}** to-do item(s) to the table."
        if added_count
        else "ℹ️ All preview items already exist in the table; no duplicates were added."
    )
    return updated_todos, df, format_progress_text(updated_todos), "", status