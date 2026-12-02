from datetime import datetime, timezone


def utcnow():
    """Naive UTC datetime (matches the naive values stored in the DB)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
