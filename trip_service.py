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


def segments_to_df(segments: list[dict]) -> pd.DataFrame:
    rows = []
    for idx, seg in enumerate(segments or [], start=1):
        rows.append([
            f"{idx}",
            seg.get("origin", ""),
            seg.get("destination", ""),
            seg.get("date") or "-",
        ])
    return pd.DataFrame(
        rows,
        columns=["ID", "Origin", "Destination", "Date"],
    )


def format_segments_summary(segments: list[dict]) -> str:
    if not segments:
        return "No trip segments added yet. Please enter the origin, destination, and travel dates above, then click “Add Trip Segment”."

    route_parts = []
    for seg in segments:
        o = seg.get("origin") or "未填"
        d = seg.get("destination") or "未填"
        route_parts.append(f"{o}→{d}")

    route_str = " ｜ ".join(route_parts)

    return f"🗺️ 共 **{len(segments)}** 段行程：**{route_str}**"


def add_trip_segment(origin, destination, date, segments):
    segments = [dict(s) for s in (segments or [])]
    o = (origin or "").strip()
    d = (destination or "").strip()
    dt = parse_date(date)

    if not o and not d:
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
            origin,
            destination,
            date,
            "⚠️ 请至少填写出发地或目的地。",
        )

    new_seg = {
        "origin": o or "未填出发地",
        "destination": d or "未填目的地",
        "date": dt.isoformat() if dt else "",
    }
    segments.append(new_seg)

    return (
        segments,
        segments_to_df(segments),
        format_segments_summary(segments),
        destination,
        "",
        None,
        f"✅ 已加入第 {len(segments)} 段行程：{new_seg['origin']} → {new_seg['destination']}。",
    )


def delete_trip_segment(segments):
    segments = [dict(s) for s in (segments or [])]
    if not segments:
        return (
            segments,
            segments_to_df(segments),
            format_segments_summary(segments),
            "ℹ️ 当前没有可删除的行程段。",
        )

    removed = segments.pop()
    return (
        segments,
        segments_to_df(segments),
        format_segments_summary(segments),
        f"🗑️ 已删除第 {len(segments)} 段行程（{removed['origin']} → {removed['destination']}）。",
    )


def clear_trip_segments(segments):
    count = len(segments or [])
    msg = f"🧹 已清空全部 {count} 段行程。" if count else "ℹ️ 当前行程段已为空。"
    return [], segments_to_df([]), format_segments_summary([]), "", None, msg