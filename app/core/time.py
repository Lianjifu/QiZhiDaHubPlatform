"""时间处理。

SQLite 的 DATETIME 列不保存时区信息，读回的 datetime 一律是 naive 的。
库里存的是 UTC 墙钟时间，比较之前补上 UTC 时区再比。
"""

from datetime import UTC, datetime


def as_utc(value: datetime | None) -> datetime | None:
    """把从库里读出的 naive datetime 按 UTC 补齐时区。"""
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)
