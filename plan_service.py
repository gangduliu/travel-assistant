import pandas as pd


def plan_to_df(plan_rows: list[list]) -> pd.DataFrame:
    rows = []
    for row in plan_rows or []:
        if len(row) >= 5:
            rows.append([
                str(row[0]).strip(),
                str(row[1]).strip(),
                str(row[2]).strip(),
                str(row[3]).strip(),
                str(row[4]).strip(),
            ])
    return pd.DataFrame(
        rows,
        columns=["Day", "Date", "Destination", "Time Slot", "Activity & Notes"],
    )


def format_plan_summary(plan_rows: list[list]) -> str:
    rows = plan_rows or []
    if not rows:
        return "No trip plan generated yet. Add trip segments above, then click **Generate Trip Plan Preview**."
    days_count = len({str(r[0]).strip() for r in rows if len(r) > 0 and str(r[0]).strip()})
    return f"📅 **{days_count}** day(s) planned · **{len(rows)}** plan item(s)"


def parse_preview_to_rows(preview_text: str) -> list[list[str]]:
    """
    Expected line format:
    Day 1 | 2026-05-01 | Bangkok | Morning | Grand Palace - Arrive early to avoid crowds.
    Falls back gracefully if fewer than 5 pipe-separated parts are provided.
    """
    parsed = []
    for raw_line in (preview_text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 5:
            parsed.append([
                parts[0] or "Day 1",
                parts[1] or "-",
                parts[2] or "-",
                parts[3] or "Anytime",
                " | ".join(parts[4:]),
            ])
        elif len(parts) == 4:
            parsed.append([parts[0], "-", parts[1], parts[2], parts[3]])
        else:
            parsed.append(["Day 1", "-", "-", "Anytime", line])
    return parsed


def confirm_add_preview_plan(preview_text: str, current_plan: list[list]):
    new_rows = parse_preview_to_rows(preview_text)
    if not new_rows:
        return (
            current_plan or [],
            plan_to_df(current_plan or []),
            format_plan_summary(current_plan or []),
            preview_text or "",
            "⚠️ No trip plan items in the preview box to apply.",
        )

    return (
        new_rows,
        plan_to_df(new_rows),
        format_plan_summary(new_rows),
        "",
        f"✅ Applied **{len(new_rows)}** item(s) to the trip plan table.",
    )


def clear_plan(current_plan: list[list]):
    count = len(current_plan or [])
    msg = f"🧹 Cleared all {count} trip plan item(s)." if count else "ℹ️ Trip plan is already empty."
    return [], plan_to_df([]), format_plan_summary([]), msg