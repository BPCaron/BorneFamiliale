from datetime import date, datetime, time


def event_sort_key(event):
    """
    Clé de tri des événements déjà sérialisés (dates en texte ISO).

    Python compare les tuples élément par élément : par jour, puis journées
    entières (0) avant les événements avec heures (1), puis par heure, et
    enfin par id pour un ordre stable.
    """
    if event["is_all_day"]:
        return (
            date.fromisoformat(event["start_date"]),
            0,
            time.min,
            event["id"],
        )

    start = datetime.fromisoformat(event["start"])

    return (
        start.date(),
        1,
        start.time(),
        event["id"],
    )
