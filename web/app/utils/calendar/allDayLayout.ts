import type { CalendarEvent } from "~/types/calendar";
import { format } from "date-fns";

/** Position horizontale : index du premier jour et nombre de jours couverts. */
interface AllDayEventSpan {
    startIndex: number;
    span: number;
}

/** Position complète d'un événement ; row est la rangée, à partir de 0. */
interface AllDayEventPlacement extends AllDayEventSpan {
    event: CalendarEvent;
    row: number;
}

/**
 * Calcule quels jours affichés un événement couvre.
 * Un événement qui déborde de la semaine est coupé à ses limites.
 * Renvoie null s'il n'est pas « journée entière » ou s'il est hors période.
 */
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
        // En AAAA-MM-JJ, comparer les textes revient à comparer les dates.
        // "<" et non "<=" : la date de fin est exclue.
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

/**
 * Attribue une rangée à chaque événement pour qu'aucun ne se chevauche.
 *
 * Exemple, du lundi au jeudi :
 *   rangée 0 : [Camp  L M M] [Congé J]
 *   rangée 1 :        [Visite M M]
 */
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

    // Par jour de début, puis les plus longs d'abord, pour des rangées compactes.
    placements.sort((a, b) => {
        if (a.startIndex === b.startIndex) {
            return b.span - a.span;
        }

        return a.startIndex - b.startIndex;
    });

    // rowEnds[i] = index du premier jour libre de la rangée i.
    const rowEnds: number[] = [];

    placements.forEach((placement) => {
        const endIndex = placement.startIndex + placement.span
        // Première rangée déjà libérée quand cet événement commence.
        const availableRow = rowEnds.findIndex(
            (rowEnd) => rowEnd <= placement.startIndex
        );
        // Aucune rangée libre : on en ouvre une nouvelle.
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