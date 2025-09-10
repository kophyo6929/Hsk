from datetime import datetime, timedelta

# Myanmar Standard Time is UTC+6:30
MMT_OFFSET = timedelta(hours=6, minutes=30)

def convert_utc_to_mmt(utc_dt: datetime) -> datetime:
    """Converts a naive UTC datetime object to a naive MMT datetime object."""
    if not isinstance(utc_dt, datetime):
        return utc_dt # Return original if not a datetime object
    return utc_dt + MMT_OFFSET