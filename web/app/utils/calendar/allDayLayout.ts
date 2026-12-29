import type { CalendarEvent } from "~/types/calendar";
import { format } from "date-fns";

interface AllDayEventSpan {
    startIndex: number;
    span: number;
}

interface AllDayEventPlacement extends AllDayEventSpan {
    event: CalendarEvent;
    row: number;
}

export function getAllDayEventSpan(
    event: CalendarEvent,
    days: Date[],
): AllDayEventSpan | null {
    if (!event.is_all_day || event.start_date === null || event.end_date === null) {
        return null
    }
    const startDate = event.start_date;
    const endDate = event.end_date;

    const eventDaysInSpan: Date[] = [];

    days.forEach((day) => {
        const dayDate = format(day, "yyyy-MM-dd");
        if ( dayDate >= startDate && dayDate < endDate) {
            eventDaysInSpan.push(day);
        }
    })

    if (eventDaysInSpan.length === 0) {
        return null
    }

    const startIndex = days.indexOf(eventDaysInSpan[0]);
    const span = eventDaysInSpan.length;

    return { startIndex, span };
}

export function getAllDayEventLayout(
    events: CalendarEvent[],
    days: Date[],
): AllDayEventPlacement[] {
    const placements: AllDayEventPlacement[] = [];

    events.forEach((event) => {
        const result = getAllDayEventSpan(event, days);
        if (result === null) {
            return;
        }
        const allDayEvent =  {
            event: event,
            startIndex: result.startIndex,
            span: result.span,
            row: 0,
        }
        placements.push(allDayEvent);
    })

    placements.sort((a, b) => {
        if (a.startIndex === b.startIndex) {
            return b.span - a.span;
        }

        return a.startIndex - b.startIndex;
    });

    const rowEnds: number[] = [];

    placements.forEach((placement) => {
        const endIndex = placement.startIndex + placement.span
        const availableRow = rowEnds.findIndex(
            (rowEnd) => rowEnd <= placement.startIndex
        );
        if (availableRow === -1) {
            rowEnds.push(endIndex)
            placement.row = rowEnds.length - 1;
            return;
        }
        rowEnds[availableRow] = endIndex
        placement.row = availableRow
    });

    return placements
}