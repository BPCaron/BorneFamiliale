import type { Calendar } from "~/types/calendar";

/**
 * Calendriers à proposer à l'écran : actifs et contenant des événements.
 * VEVENT = événements. Les listes de rappels iCloud (VTODO) sont exclues.
 */
export function getEventCalendars(calendars: Calendar[]): Calendar[] {
    return calendars.filter(
        (calendar) =>
            calendar.is_active && calendar.components.includes("VEVENT")
    );
}

/**
 * Traduit le paramètre d'URL "calendars" en liste d'ids.
 * - null (absent) : tous les calendriers disponibles ;
 * - "" (vide) : aucun ;
 * - "1,4" : ceux-là, sans doublon ni id inconnu.
 */
export function getSelectedCalendarIds(
    calendarsParam: string | null,
    availableCalendarIds: number[],
): number[] {

    if (calendarsParam === null)
        return availableCalendarIds;

    if (calendarsParam.trim() === "")
        return [];

    const selectedCalendarIds = calendarsParam
            .split(",")
            .map((id) => Number(id.trim()))
            .filter((id) => Number.isInteger(id));

    const availableSet = new Set(availableCalendarIds);
    const validCalendarIds = selectedCalendarIds.filter((id) =>
    availableSet.has(id)
    );
    // Un Set ne garde qu'un exemplaire de chaque valeur.
    return [...new Set(validCalendarIds)];
}