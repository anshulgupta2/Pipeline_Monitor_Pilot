"""Schedule window helpers for pipeline and scheduled jobs."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

DAY_MAP = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}


def in_schedule_window(schedule: dict | None) -> bool:
    if not schedule:
        return True
    tz_name = schedule.get("timezone", "Asia/Kolkata")
    tz = ZoneInfo(tz_name)
    now = datetime.now(tz)
    day_cfg = str(schedule.get("day_of_week", "friday")).lower()
    target_day = DAY_MAP.get(day_cfg, 4)
    if now.weekday() != target_day:
        return False
    after_time = str(schedule.get("after_time", "17:00"))
    hour, minute = (int(p) for p in after_time.split(":"))
    return (now.hour, now.minute) >= (hour, minute)
