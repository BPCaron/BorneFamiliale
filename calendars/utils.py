from datetime import date, datetime, time


def event_sort_key(event):
    if event["is_all_day"]:
        return (
            date.fromisoformat(event["start_date"]),
            0,
            time.min,
        )

    start = datetime.fromisoformat(event["start"])

    return (
        start.date(),
        1,
        start.time(),
    )