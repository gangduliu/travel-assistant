from datetime import datetime
import pandas as pd


def parse_date(val):
    if not val:
        return None
    text = str(val).strip()[:10]
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def calc_segment_days(start_str: str | None, end_str: str | None) -> int | None:
    s_dt = parse_date(start_str)
    e_dt = parse_date(end_str)
    if s_dt and e_dt and e_dt > s_dt:
        return (e_dt - s_dt).days
    return None


def calc_total_days(segments: list[dict]) -> int:
    total = 0
    for seg in segments or []:
        days = seg.get("days")
        if isinstance(days, int) and days > 0:
            total += days
        else:
            d = calc_segment_days(seg.get("start_date"), seg.get("end_date"))
            if d:
                total += d
    return total


def segments_to_df(segments: list[dict]) -> pd.DataFrame:
    rows = []
    for idx, seg in enumerate(segments or [], start=1):
        s_date = seg.get("start_date") or "-"
        e_date = seg.get("end_date") or "-"
        date_range = f"{s_date} → {e_date}"
        days_val = seg.get("days")
        days_str = f"{days_val}d" if isinstance(days_val, int) and days_val > 0 else "-"
        rows.append([
            f"Leg {idx}",
            seg.get("destination", ""),
            date_range,
            days_str,
        ])
    return pd.DataFrame(
        rows,
        columns=["#", "Destination", "Dates", "Days"],
    )


def format_segments_summary(segments: list[dict]) -> str:
    if not segments:
        return (
            "No trip segments added yet. Enter Destination, Start Date, and End Date above, "
            "then click **Add Trip**."
        )

    route_parts = []
    for seg in segments:
        d = seg.get("destination") or "Unspecified"
        days = seg.get("days")
        if isinstance(days, int) and days > 0:
            route_parts.append(f"{d} ({days}d)")
        else:
            route_parts.append(d)

    route_str = " → ".join(route_parts)
    total_days = calc_total_days(segments)
    days_info = f" · Total **{total_days}** days" if total_days > 0 else ""
    return f"🗺️ **{len(segments)}** trip segment(s){days_info}: **{route_str}**"


def add_trip_segment(destination, start_date, end_date, segments):
    segments = [dict(s) for s in (segments or [])]
    d = (destination or "").strip()
    s_dt = parse_date(start_date)
    e_dt = parse_date(end_date)

    if not d or not s_dt or not e_dt:
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
            destination,
            start_date,
            end_date,
            "⚠️ Destination, Start Date, and End Date are all required.",
        )

    if e_dt <= s_dt:
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
            destination,
            start_date,
            end_date,
            "⚠️ End Date must be later than Start Date.",
        )

    if segments:
        prev_end = parse_date(segments[-1].get("end_date"))
        if prev_end and s_dt != prev_end:
            return (
                segments,
                segments_to_df(segments),
                format_segments_summary(segments),
                destination,
                start_date,
                end_date,
                f"⚠️ Start Date must match the previous segment's End Date ({prev_end.isoformat()}).",
            )

    days = (e_dt - s_dt).days
    new_seg = {
        "destination": d,
        "start_date": s_dt.isoformat(),
        "end_date": e_dt.isoformat(),
        "days": days,
    }
    segments.append(new_seg)

    next_start_date = e_dt.isoformat()
    return (
        segments,
        segments_to_df(segments),
        format_segments_summary(segments),
        "",
        next_start_date,
        None,
        f"✅ Added stop #{len(segments)}: {d} ({days}d).",
    )


def format_segments_list(segments: list[dict] | None) -> str:
    segs = segments or []
    if not segs:
        return "_No trip segments added yet._"

    lines = []
    for idx, seg in enumerate(segs, start=1):
        dest = str(seg.get("destination") or "-").strip()
        start_d = str(seg.get("start_date") or "-").strip()
        end_d = str(seg.get("end_date") or "-").strip()
        days = seg.get("days", "-")
        lines.append(f"{idx}. **{dest}** · {start_d} → {end_d} ({days}d)")
    return "\n".join(lines)


def delete_trip_segment(segments):
    segments = [dict(s) for s in (segments or [])]
    if not segments:
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
            "ℹ️ No trip segments to delete.",
        )

    removed = segments.pop()
    return (
        segments,
        segments_to_df(segments),
        format_segments_summary(segments),
        f"🗑️ Removed stop ({removed['destination']}). {len(segments)} segment(s) remaining.",
    )


def clear_trip_segments(segments):
    count = len(segments or [])
    msg = f"🧹 Cleared all {count} trip segment(s)." if count else "ℹ️ Trip segments list is already empty."
    return [], segments_to_df([]), format_segments_summary([]), msg