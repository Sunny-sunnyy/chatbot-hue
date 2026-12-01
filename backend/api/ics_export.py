"""RFC 5545 `.ics` calendar export for v2 itineraries (Asia/Ho_Chi_Minh VTIMEZONE)."""
import datetime as dt
import re
from typing import Any

from api.canonical_itinerary import MAP_PREFIX, normalize_itinerary

TZID = "Asia/Ho_Chi_Minh"
TIME_SUGGESTED_NOTE = "Giờ gợi ý theo thời lượng tham quan — kiểm lại giờ mở cửa trước khi đi."
ALL_DAY_NOTE = "Chưa có khung giờ cố định — kiểm lại giờ mở cửa trước khi đi."
MULTI_SLOT_NOTE = "Có nhiều suất — chọn suất khác nếu cần."
LODGING_DISCLAIMER = "Đây là giờ gợi ý. Hãy xác nhận giờ, giá và phòng còn trống với nơi ở hoặc trên trang đặt phòng."
_TIME_RE = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")
_EVENT_ITEM_TYPES = frozenset({"tham_quan", "hoat_dong_toi"})


class MissingDepartureDateError(ValueError):
    """Raised when an itinerary lacks a departure date (`ngay_di is None`)."""


def parse_time_range_v2(time_text: str | None, item_type: str) -> tuple[int, int, bool] | None:
    """Parse item time text into `(start_minutes, end_minutes, has_multiple_slots)` or None."""
    if not isinstance(time_text, str) or not time_text.strip():
        return None
    marks = []
    for hour_str, minute_str in _TIME_RE.findall(time_text):
        hour, minute = int(hour_str), int(minute_str)
        if 0 <= hour < 24 and 0 <= minute < 60:
            marks.append(hour * 60 + minute)
    if not marks:
        return None
    if "suất" in time_text.casefold():
        return marks[0], marks[0] + 60, True
    if len(marks) >= 2 and marks[1] > marks[0]:
        return marks[0], marks[1], False
    duration = 60 if item_type == "hoat_dong_toi" else 90
    return marks[0], marks[0] + duration, False


def escape_ics(value: Any) -> str:
    """Escape `\\`, `;`, `,`, and newlines per RFC 5545 §3.3.11."""
    text = str(value or "").replace("\r\n", "\n").replace("\r", "\n")
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold_ics_line_75(line: str) -> str:
    """Fold a content line to <= 75 UTF-8 bytes per RFC 5545 §3.1."""
    folded: list[str] = []
    current: list[str] = []
    byte_count = 0
    for ch in line:
        size = len(ch.encode("utf-8"))
        if byte_count + size > 75:
            folded.append("".join(current))
            current = [" ", ch]
            byte_count = 1 + size
        else:
            current.append(ch)
            byte_count += size
    folded.append("".join(current))
    return "\r\n".join(folded)


def _format_local_dt(date_iso: str, minutes_from_midnight: int) -> str:
    parsed = dt.date.fromisoformat(date_iso)
    moment = dt.datetime(parsed.year, parsed.month, parsed.day, 0, 0) + dt.timedelta(minutes=minutes_from_midnight)
    return moment.strftime("%Y%m%dT%H%M%S")


def _format_date(date_iso: str, day_offset: int = 0) -> str:
    parsed = dt.date.fromisoformat(date_iso) + dt.timedelta(days=day_offset)
    return parsed.strftime("%Y%m%d")


def _join_description(lines: list[str | None]) -> str:
    return "\n".join(str(x).replace("**", "").strip() for x in lines if x and str(x).strip())


def _calendar_header(num_days: int, start_date_iso: str) -> list[str]:
    start_date_vn = "/".join(reversed(start_date_iso.split("-")))
    return [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Tro ly Hue//Len ke hoach v2//VI",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{escape_ics(f'Lịch Huế {num_days} ngày từ {start_date_vn}')}",
        f"X-WR-TIMEZONE:{TZID}",
        "BEGIN:VTIMEZONE",
        f"TZID:{TZID}",
        f"X-LIC-LOCATION:{TZID}",
        "BEGIN:STANDARD",
        "TZOFFSETFROM:+0700",
        "TZOFFSETTO:+0700",
        "TZNAME:+07",
        "DTSTART:19700101T000000",
        "END:STANDARD",
        "END:VTIMEZONE",
    ]


def _append_item_event(
    lines: list[str],
    item: dict,
    date_iso: str,
    uid_prefix: str,
    sequence: int,
    stamp: str,
    safety_text: str | None,
    descriptions: dict[str, str] | None,
) -> bool:
    """Append one item VEVENT; return True if emitted as an all-day event."""
    parsed_time = parse_time_range_v2(item.get("gio"), str(item.get("loai")))
    desc_line = item.get("cau") or (descriptions or {}).get(item.get("id_muc", ""))
    map_url = item.get("map_url")
    has_map = isinstance(map_url, str) and map_url.startswith(MAP_PREFIX)
    uid_line = f"UID:{uid_prefix}-{item['id_muc']}@tro-ly-hue"
    common_tail = [
        f"SUMMARY:{escape_ics(item['ten'])}",
        f"LOCATION:{escape_ics(item['ten'] + ', Huế')}",
    ]
    if parsed_time is None:
        desc = _join_description([
            safety_text,
            item.get("ghi_chu"),
            desc_line,
            ALL_DAY_NOTE,
            map_url if has_map else None,
        ])
        lines.extend([
            "BEGIN:VEVENT",
            uid_line,
            f"SEQUENCE:{int(sequence)}",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{_format_date(date_iso)}",
            f"DTEND;VALUE=DATE:{_format_date(date_iso, 1)}",
            *common_tail,
            f"DESCRIPTION:{escape_ics(desc)}",
            *([f"URL;VALUE=URI:{map_url}"] if has_map else []),
            "END:VEVENT",
        ])
        return True
    start_min, end_min, has_slots = parsed_time
    desc = _join_description([
        safety_text,
        item.get("ghi_chu"),
        desc_line,
        TIME_SUGGESTED_NOTE,
        MULTI_SLOT_NOTE if has_slots else None,
        map_url if has_map else None,
    ])
    lines.extend([
        "BEGIN:VEVENT",
        uid_line,
        f"SEQUENCE:{int(sequence)}",
        f"DTSTAMP:{stamp}",
        f"DTSTART;TZID={TZID}:{_format_local_dt(date_iso, start_min)}",
        f"DTEND;TZID={TZID}:{_format_local_dt(date_iso, end_min)}",
        *common_tail,
        f"DESCRIPTION:{escape_ics(desc)}",
        *([f"URL;VALUE=URI:{map_url}"] if has_map else []),
        "END:VEVENT",
    ])
    return False


def _append_lodging_events(
    lines: list[str],
    lodging: dict,
    days: list[dict],
    uid_prefix: str,
    sequence: int,
    stamp: str,
    safety_text: str | None,
) -> int:
    properties = lodging["co_so"]
    names = "; ".join(
        prop["ten"] + (f" ({prop['dia_chi']})" if prop.get("dia_chi") else "")
        for prop in properties[:3]
        if prop.get("ten")
    )
    area_name = lodging.get("ten_khu") or "Huế"
    label = str(lodging.get("nhan") or "").strip()
    if not label:
        disclaimer = LODGING_DISCLAIMER
    elif LODGING_DISCLAIMER not in label:
        disclaimer = f"{label} {LODGING_DISCLAIMER}"
    else:
        disclaimer = label
    first_map = next(
        (
            prop.get("map_url")
            for prop in properties
            if isinstance(prop.get("map_url"), str) and prop["map_url"].startswith(MAP_PREFIX)
        ),
        None,
    )
    first_name = properties[0].get("ten") or area_name
    added = 0
    for code, title, date_iso, start_min, end_min in (
        ("checkin", f"Gợi ý giờ nhận phòng — {first_name}", days[0]["ngay_thang"], 14 * 60, 15 * 60),
        ("checkout", f"Gợi ý giờ trả phòng — {first_name}", days[-1]["ngay_thang"], 11 * 60, 12 * 60),
    ):
        desc = _join_description([
            safety_text,
            f"Khu gợi ý: {area_name}.",
            f"Cơ sở tham khảo: {names}." if names else None,
            disclaimer,
        ])
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid_prefix}-{code}@tro-ly-hue",
            f"SEQUENCE:{int(sequence)}",
            f"DTSTAMP:{stamp}",
            f"DTSTART;TZID={TZID}:{_format_local_dt(date_iso, start_min)}",
            f"DTEND;TZID={TZID}:{_format_local_dt(date_iso, end_min)}",
            f"SUMMARY:{escape_ics(title)}",
            f"LOCATION:{escape_ics(f'{area_name}, Huế')}",
            f"DESCRIPTION:{escape_ics(desc)}",
            *([f"URL;VALUE=URI:{first_map}"] if first_map else []),
            "END:VEVENT",
        ])
        added += 1
    return added


def build_ics(
    itinerary_or_canonical: dict,
    descriptions: dict[str, str] | None = None,
    *,
    timestamp: dt.datetime | None = None,
    safety_notice: str | None = None,
    sequence: int = 0,
) -> dict[str, Any]:
    """Build `.ics` v2 payload from `CanonicalItinerary` or raw `lich`."""
    canonical = (
        itinerary_or_canonical
        if itinerary_or_canonical.get("schema_version") == "1.0"
        else normalize_itinerary(itinerary_or_canonical, descriptions, safety_notice=safety_notice)
    )
    days = canonical.get("ngay") or []
    params = canonical.get("tham_so") or {}
    if not days or not params.get("ngay_di") or not all(day.get("ngay_thang") for day in days):
        raise MissingDepartureDateError("Lịch chưa có ngày đi — vui lòng chọn ngày đi để xuất tệp .ics.")

    raw_safety = safety_notice if safety_notice is not None else canonical.get("an_toan")
    safety_text = str(raw_safety).strip() if raw_safety and str(raw_safety).strip() else None
    stamp_dt = (timestamp or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    stamp = stamp_dt.strftime("%Y%m%dT%H%M%SZ")
    start_date_iso = days[0]["ngay_thang"]
    itinerary_id = str(canonical.get("lich_id") or "").strip()
    uid_prefix = f"{start_date_iso}-{itinerary_id}" if itinerary_id else start_date_iso

    lines = _calendar_header(len(days), start_date_iso)
    event_count = 0
    all_day_count = 0
    lodging_count = 0

    for day in days:
        date_iso = day["ngay_thang"]
        for item in day.get("muc") or []:
            if item.get("loai") not in _EVENT_ITEM_TYPES:
                continue
            is_all_day = _append_item_event(
                lines, item, date_iso, uid_prefix, sequence, stamp, safety_text, descriptions,
            )
            all_day_count += int(is_all_day)
            event_count += 1

    lodging = canonical.get("o_dau")
    if isinstance(lodging, dict) and (lodging.get("co_so") or []) and len(days) >= 2:
        lodging_count = _append_lodging_events(lines, lodging, days, uid_prefix, sequence, stamp, safety_text)
        event_count += lodging_count

    lines.append("END:VCALENDAR")
    ics_text = "\r\n".join(fold_ics_line_75(line) for line in lines) + "\r\n"
    return {
        "ics": ics_text,
        "so_su_kien": event_count,
        "so_ca_ngay": all_day_count,
        "so_o_dau": lodging_count,
    }
