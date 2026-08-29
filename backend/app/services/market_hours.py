"""NYSE regular-session market hours check (US/Eastern)."""

from datetime import datetime, time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
MARKET_OPEN = time(9, 30)
MARKET_CLOSE = time(16, 0)


def is_market_open(now: datetime | None = None) -> bool:
    """Return True during Mon–Fri 9:30–16:00 ET (regular session)."""
    moment = now or datetime.now(tz=ET)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=ET)
    else:
        moment = moment.astimezone(ET)

    if moment.weekday() >= 5:
        return False
    current = moment.time()
    return MARKET_OPEN <= current < MARKET_CLOSE
