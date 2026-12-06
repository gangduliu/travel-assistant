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
            "⚠️ Please add at least one trip segment (or add a few to-dos first) before generating a preview.",
        )

    system_prompt = (
        "You are a focused Travel To-Do Planning Assistant. "
        "Based on the user's multi-segment trip details (destinations, start/end dates, and days) "
        "and existing to-do items, suggest practical pre-trip or on-trip action items that are missing. "
        'Output valid JSON only in the exact format: {"todos": ["Task 1", "Task 2"]}. '
        "Keep each item concise, specific, and actionable, without numbering prefixes."
    )

    existing_tasks = [t[1] for t in todos if len(t) > 1]
    user_prompt = (
        f"Trip segments: {segs}\n"
        f"Existing to-dos: {existing_tasks}\n"
        "Generate 4 to 6 high-value supplementary to-do items based on the route, dates/duration, "
        "and existing checklist without duplicating existing items."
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
        new_tasks = extract_todo_list(res.choices[0].message.content)  # type: ignore
    except Exception as e:
        return current_preview or "", f"⚠️ Failed to generate to-do preview: {e}"

    existing_set = {str(row[1]).strip() for row in todos if len(row) > 1}
    filtered = [task for task in new_tasks if task not in existing_set]

    if not filtered:
        return current_preview or "", "ℹ️ Your current to-do list already covers these well; no new unique items generated."

    preview_text = "\n".join(filtered)
    return (
        preview_text,
        f"📝 Generated **{len(filtered)}** to-do item(s) in preview. Edit or trim below, then click **Confirm Add to Table**.",
    )