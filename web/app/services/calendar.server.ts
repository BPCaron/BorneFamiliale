import { createServerApi } from "../server/api.server";
import type { Calendar, CalendarEvent } from "../types/calendar";

/** Tous les calendriers, y compris les inactifs : le filtrage se fait dans la route. */
export async function getCalendars(): Promise<Calendar[]> {
    const api = createServerApi();
    const response = await api.get<Calendar[]>("/calendars/");
    return response.data;
}

/**
 * Événements d'une période, récurrences déjà déployées par Django.
 *
 * @param start Premier jour inclus (AAAA-MM-JJ).
 * @param end Jour de fin exclu (AAAA-MM-JJ).
 * @param calendars Ids à inclure. Absent : tous les calendriers actifs.
 */
export async function getEvents(
    start: string,
    end: string,
    calendars?: number[],
): Promise<CalendarEvent[]> {
    // Aucun calendrier sélectionné : inutile d'appeler l'API.
    if (calendars?.length === 0) {
        return [];
    }
    const api = createServerApi();
    const response = await api.get<CalendarEvent[]>("/events/", {
        params: {
            start,
            end,
            calendars: calendars?.join(","),
        },
    });
    return response.data;
}