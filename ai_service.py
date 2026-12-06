import json
import re
from config import MODEL_ID, client

GRANULARITY_DETAILED = "detailed"  # 3 slots: Morning / Afternoon / Evening
GRANULARITY_BALANCED = "balanced"  # 2 slots: Daytime / Night
GRANULARITY_OVERVIEW = "overview"  # 1 slot: All Day


def has_chinese_destination(segments: list[dict] | None, plan_items=None) -> bool:
    for seg in segments or []:
        dest = str(seg.get("destination") or "")
        if re.search(r"[\u4e00-\u9fff]", dest):
            return True

    for row in plan_items or []:
        if isinstance(row, dict):
            dest = str(row.get("destination") or "")
        elif isinstance(row, (list, tuple)) and len(row) >= 3:
            dest = str(row[2] or "")
        else:
            dest = ""
        if re.search(r"[\u4e00-\u9fff]", dest):
            return True

    return False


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


def _summarize_plan_for_todos(plan_items) -> list[str]:
    summary = []
    for row in (plan_items or []):
        if isinstance(row, dict):
            day = str(row.get("day") or "").strip()
            date = str(row.get("date") or "").strip()
            dest = str(row.get("destination") or "").strip()
            slot = str(row.get("time_slot") or "").strip()
            act = str(row.get("activity") or "").strip()
            if act:
                summary.append(f"{day} ({date}) [{dest} - {slot}]: {act}")
        elif isinstance(row, (list, tuple)) and len(row) >= 5:
            day, date, dest, slot, act = [str(x).strip() for x in row[:5]]
            if act:
                summary.append(f"{day} ({date}) [{dest} - {slot}]: {act}")
    return summary


def preview_todos_from_trip(segments, todos, current_preview, plan_items=None):
    todos = list(todos or [])
    segs = segments or []
    plan_summary = _summarize_plan_for_todos(plan_items)
    has_segments = len(segs) > 0
    has_todos = len(todos) > 0
    has_plan = len(plan_summary) > 0

    if not has_segments and not has_todos and not has_plan:
        return (
            current_preview or "",
            "⚠️ Please add at least one trip segment or trip plan item before generating a to-do preview.",
        )

    use_chinese = has_chinese_destination(segs, plan_items)
    lang_rule = (
        "All strings inside the JSON `todos` array MUST be written in Simplified Chinese."
        if use_chinese
        else "All strings inside the JSON `todos` array MUST be written in English."
    )

    system_prompt = (
        "You are a focused Travel To-Do Planning Assistant. "
        "Based on the user's trip segments, generated day-by-day trip plan (attractions, dining, transit, notes), "
        "and existing to-do items, identify practical pre-trip or on-trip action items that are missing—such as "
        "attraction tickets/reservations, time-slot bookings, airport/city transit passes, or weather/gear prep. "
        f"{lang_rule} "
        'Output valid JSON only in the exact format: {"todos": ["Task 1", "Task 2"]}. '
        "Keep each item concise, specific, and actionable, without numbering prefixes."
    )

    existing_tasks = [t[1] for t in todos if len(t) > 1]
    user_prompt = (
        f"Trip segments: {segs}\n"
        f"Generated trip plan items: {plan_summary}\n"
        f"Existing to-dos: {existing_tasks}\n"
        "Generate 4 to 6 high-value supplementary to-do items grounded in the trip plan "
        "and route without duplicating existing to-dos."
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

    existing_set = {str(row[1]).strip().lower() for row in todos if len(row) > 1}
    filtered = [task for task in new_tasks if task.strip().lower() not in existing_set]

    if not filtered:
        return current_preview or "", "ℹ️ Your current to-do list already covers these well; no new unique items generated."

    preview_text = "\n".join(filtered)
    return (
        preview_text,
        f"📝 Generated **{len(filtered)}** to-do item(s) based on your trip and plan. Edit below, then click **Confirm Add to Table**.",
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


def get_granularity_config(granularity: str | None, use_chinese: bool) -> tuple[str, list[str], str]:
    gran = (granularity or GRANULARITY_DETAILED).strip()
    if gran == GRANULARITY_BALANCED:
        if use_chinese:
            slots = ["白天", "夜晚"]
            rule = (
                "Balanced mode: organize each day into 2 time slots (`白天` and `夜晚`) with moderate pacing. "
                "Use only `白天` or `夜晚` for `time_slot`."
            )
        else:
            slots = ["Daytime", "Night"]
            rule = (
                "Balanced mode: organize each day into 2 time slots (`Daytime` and `Night`) with moderate pacing. "
                "Use only `Daytime` or `Night` for `time_slot`."
            )
        return rule, slots, slots[0]

    if gran == GRANULARITY_OVERVIEW:
        if use_chinese:
            slots = ["全天"]
            rule = (
                "Overview mode: keep each day high-level as a single core theme/route summary with `time_slot` set to `全天`."
            )
        else:
            slots = ["All Day"]
            rule = (
                "Overview mode: keep each day high-level as a single core theme/route summary with `time_slot` set to `All Day`."
            )
        return rule, slots, slots[0]

    # Default: Detailed (3 slots per day)
    if use_chinese:
        slots = ["上午", "下午", "晚上"]
        rule = (
            "Detailed mode: break down each day into 3 specific time slots (`上午`, `下午`, and `晚上`). "
            "Use only `上午`, `下午`, or `晚上` for `time_slot`."
        )
    else:
        slots = ["Morning", "Afternoon", "Evening"]
        rule = (
            "Detailed mode: break down each day into 3 specific time slots (`Morning`, `Afternoon`, and `Evening`). "
            "Use only `Morning`, `Afternoon`, or `Evening` for `time_slot`."
        )
    return rule, slots, slots[0]


def normalize_time_slot(raw_slot: str, allowed_slots: list[str], default_slot: str, use_chinese: bool) -> str:
    slot = (raw_slot or "").strip()
    if slot in allowed_slots:
        return slot

    lower = slot.lower()
    if use_chinese:
        if any(k in slot for k in ("早", "上午")):
            candidate = "上午"
        elif any(k in slot for k in ("午", "下午")):
            candidate = "下午"
        elif any(k in slot for k in ("晚", "夜", "傍晚")):
            candidate = "晚上" if "晚上" in allowed_slots else "夜晚"
        elif "白天" in slot:
            candidate = "白天"
        elif "全天" in slot:
            candidate = "全天"
        else:
            candidate = default_slot
    else:
        if "morning" in lower:
            candidate = "Morning"
        elif "afternoon" in lower:
            candidate = "Afternoon"
        elif any(k in lower for k in ("evening", "night", "dusk")):
            candidate = "Evening" if "Evening" in allowed_slots else "Night"
        elif "day" in lower and "all" not in lower:
            candidate = "Daytime"
        elif "all" in lower:
            candidate = "All Day"
        else:
            candidate = default_slot

    return candidate if candidate in allowed_slots else default_slot


def preview_plan_from_trip(segments, granularity, current_preview):
    segs = segments or []
    if not segs:
        return (
            current_preview or "",
            "⚠️ Please add at least one trip segment in Travel Information first.",
        )

    use_chinese = has_chinese_destination(segs)
    granularity_rule, allowed_slots, default_slot = get_granularity_config(granularity, use_chinese)
    lang_label = "Simplified Chinese" if use_chinese else "English"

    system_prompt = (
        "You are a practical Trip Planning Assistant. "
        "Given multi-segment trip data (destination, start_date, end_date, days), "
        "create a realistic, well-paced day-by-day trip plan covering each segment's dates and duration. "
        "Include attractions, dining, transit/pacing notes, and concise practical tips. "
        f"All text values in JSON (`day`, `destination`, `time_slot`, `activity`) MUST be written in {lang_label}. "
        f"{granularity_rule} Allowed `time_slot` values: {allowed_slots}. "
        "Output valid JSON only in this exact format:\n"
        '{"items": [{"day": "Day 1", "date": "YYYY-MM-DD", "destination": "City", '
        f'"time_slot": "{default_slot}", "activity": "Place/activity and brief tip"\n'
        "Keep each activity concise and actionable."
    )

    user_prompt = (
        f"Trip segments: {segs}\n"
        f"Detail level: {granularity or GRANULARITY_DETAILED}\n"
        "Generate a day-by-day trip plan across all segments following the detail level rule. "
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
        raw_slot = str(item.get("time_slot") or default_slot).strip()
        slot = normalize_time_slot(raw_slot, allowed_slots, default_slot, use_chinese)
        act = str(item.get("activity") or "").strip()
        if act:
            lines.append(f"{day} | {date} | {dest} | {slot} | {act}")

    if not lines:
        return current_preview or "", "⚠️ Model returned empty activities. Please try again."

    return (
        "\n".join(lines),
        f"📅 Generated **{len(lines)}** trip plan item(s) in preview. Edit below if needed, then click **Apply to Trip Plan Table**.",
    )