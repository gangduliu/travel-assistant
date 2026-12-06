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


def extract_plan_items(raw_text: str) -> list[dict]:
    text = (raw_text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()

    try:
        data = json.loads(text)
        raw_list = data.get("items", data) if isinstance(data, dict) else data
        if isinstance(raw_list, list):
            return [x for x in raw_list if isinstance(x, dict)]
    except Exception:
        pass
    return []


def has_chinese_destination(segments: list[dict]) -> bool:
    for seg in segments or []:
        dest = str(seg.get("destination") or "")
        if re.search(r"[\u4e00-\u9fff]", dest):
            return True
    return False


def preview_plan_from_trip(segments, current_preview):
    segs = segments or []
    if not segs:
        return (
            current_preview or "",
            "⚠️ Please add at least one trip segment in Travel Information first.",
        )

    use_chinese = has_chinese_destination(segs)
    language_instruction = (
        "All text values in JSON (`day`, `destination`, `time_slot`, `activity`) MUST be written in Simplified Chinese."
        if use_chinese
        else "All text values in JSON (`day`, `destination`, `time_slot`, `activity`) MUST be written in English."
    )

    system_prompt = (
        "You are a practical Trip Planning Assistant. "
        "Given multi-segment trip data (destination, start_date, end_date, days), "
        "create a realistic, well-paced day-by-day trip plan covering each segment's dates and duration. "
        "Include attractions, dining, transit/pacing notes, and concise practical tips. "
        f"{language_instruction} "
        "Output valid JSON only in this exact format:\n"
        '{"items": [{"day": "Day 1", "date": "YYYY-MM-DD", "destination": "City", '
        '"time_slot": "Morning", "activity": "Place/activity and brief tip"}]}\n'
        "Keep each activity concise and actionable."
    )

    user_prompt = (
        f"Trip segments: {segs}\n"
        "Generate a day-by-day trip plan across all segments. "
        "Use exact dates within each segment when start_date and end_date are provided."
    )

    try:
        res = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            max_tokens=2048,
            temperature=0.4,
        )
        items = extract_plan_items(res.choices[0].message.content)  # type: ignore
    except Exception as e:
        return current_preview or "", f"⚠️ Failed to generate trip plan preview: {e}"

    if not items:
        return current_preview or "", "⚠️ Could not parse trip plan items from model output. Please try again."

    lines = []
    for idx, item in enumerate(items, start=1):
        day = str(item.get("day") or f"Day {idx}").strip()
        date = str(item.get("date") or "-").strip()
        dest = str(item.get("destination") or "-").strip()
        slot = str(item.get("time_slot") or "Anytime").strip()
        act = str(item.get("activity") or "").strip()
        if act:
            lines.append(f"{day} | {date} | {dest} | {slot} | {act}")

    if not lines:
        return current_preview or "", "⚠️ Model returned empty activities. Please try again."

    return (
        "\n".join(lines),
        f"📅 Generated **{len(lines)}** trip plan item(s) in preview. Edit below if needed, then click **Apply to Trip Plan Table**.",
    )