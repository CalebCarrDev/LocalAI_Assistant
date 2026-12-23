from datetime import datetime


def get_current_time():
    """
    Return the current local date and time with detailed information.
    Includes time, date, day of week, month, year, and timezone info.
    """
    now = datetime.now()

    time_str = now.strftime("%I:%M %p")
    date_str = now.strftime("%A, %B %d, %Y")
    year = now.year
    month = now.strftime("%B")
    day = now.day
    day_of_week = now.strftime("%A")
    hour = now.hour
    minute = now.minute

    return {
        "formatted": f"It is {time_str} on {date_str}.",
        "time": time_str,
        "date": date_str,
        "year": year,
        "month": month,
        "day": day,
        "day_of_week": day_of_week,
        "hour": hour,
        "minute": minute,
        "iso_format": now.isoformat()
    }