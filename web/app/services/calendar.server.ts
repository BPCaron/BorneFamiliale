import { createServerApi } from "../server/api.server";
import type { Calendar, CalendarEvent } from "../types/calendar";

export async function getCalendars(): Promise<Calendar[]> {
    const api = createServerApi();
    const response = await api.get<Calendar[]>("/calendars/");
    return response.data;
}

export async function getEvents(
    start: string,
    end: string,
    calendars?: number[],
): Promise<CalendarEvent[]> {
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