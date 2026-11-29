from datetime import datetime
import re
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


def next_segment_defaults(segments: list[dict]) -> tuple[str, str | None]:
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


def segments_to_df(segments: list[dict]) -> pd.DataFrame:
    rows = []
    for idx, seg in enumerate(segments or [], start=1):
        rows.append([
            f"{idx}",
            seg.get("origin", ""),
            seg.get("destination", ""),
            seg.get("start_date") or "-",
            seg.get("end_date") or "-",
            f"{seg['days']} days" if seg.get("days") else "TBD",
        ])
    return pd.DataFrame(
        rows,
        columns=["Segment ID", "Origin", "Destination", "Start Date", "End Date", "Duration"],
    )


def format_segments_summary(segments: list[dict]) -> str:
    if not segments:
        return "No trip segments added yet. Please enter the origin, destination, and travel dates above, then click “Add Trip Segment”."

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
    s_dt = parse_date(start_date)
    e_dt = parse_date(end_date)

    if not o and not d:
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
            origin,
            destination,
            start_date,
            end_date,
            "⚠️ 请至少填写出发地或目的地。",
        )

    if s_dt and e_dt and e_dt <= s_dt:
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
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

    updated_next_o, updated_next_s = next_segment_defaults(segments)
    return (
        segments,
        segments_to_df(segments),
        format_segments_summary(segments),
        updated_next_o,
        "",
        updated_next_s,
        None,
        f"✅ 已加入第 {len(segments)} 段行程：{new_seg['origin']} → {new_seg['destination']}。",
    )


def delete_trip_segment(seg_index_str, segments):
    segments = [dict(s) for s in (segments or [])]
    next_o, next_s = next_segment_defaults(segments)
    if not segments:
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
            next_o,
            next_s,
            "ℹ️ 当前没有可删除的行程段。",
        )

    match = re.search(r"\d+", str(seg_index_str or ""))
    if not match:
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
            next_o,
            next_s,
            "⚠️ 请输入要删除的段号（例如：1）。",
        )

    idx = int(match.group()) - 1
    if idx < 0 or idx >= len(segments):
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
            next_o,
            next_s,
            f"⚠️ 段号超出范围，当前共有 {len(segments)} 段行程。",
        )

    removed = segments.pop(idx)
    updated_next_o, updated_next_s = next_segment_defaults(segments)
    return (
        segments,
        segments_to_df(segments),
        format_segments_summary(segments),
        updated_next_o,
        updated_next_s,
        f"🗑️ 已删除第 {idx + 1} 段行程（{removed['origin']} → {removed['destination']}）。",
    )


def clear_trip_segments(segments):
    count = len(segments or [])
    msg = f"🧹 已清空全部 {count} 段行程。" if count else "ℹ️ 当前行程段已为空。"
    return [], segments_to_df([]), format_segments_summary([]), "", None, msg