import { describe, it, expect } from "vitest";
import type { Calendar } from "~/types/calendar";
import { getEventCalendars, getSelectedCalendarIds } from "./filters";

function createCalendar(
    id: number,
    is_active: boolean,
    components: string[],
): Calendar {
    return {
        id,
        name: `Calendrier ${id}`,
        display_name: "",
        effective_name: `Calendrier ${id}`,
        components,
        is_active,
        last_sync: null,
        color: "#CBD5E1",
        text_color: "",
    };
}

describe("getEventCalendars", () => {

    it("garde seulement les calendriers actifs contenant des événements", () => {
        const calendars = [
            createCalendar(1, true, ["VEVENT"]),
            createCalendar(2, false, ["VEVENT"]),
            createCalendar(3, true, ["VTODO"]),
            createCalendar(4, true, ["VEVENT", "VTODO"]),
            createCalendar(5, true, []),
        ];

        const ids = getEventCalendars(calendars).map((calendar) => calendar.id);

        expect(ids).toEqual([1, 4]);
    });

});

describe("getSelectedCalendarIds", () => {

    it.each([
        [null, [2, 4, 5], [2, 4, 5]],
        ["", [2, 4, 5], []],
        ["   ", [2, 4, 5], []],
        ["2,4", [2, 4, 5], [2, 4]],
        ["2,9999", [2, 4, 5], [2]],
        ["abc", [2, 4, 5], []],
        ["2,2,4", [2, 4, 5], [2, 4]],
        [" 2 , 4 ", [2, 4, 5], [2, 4]],
        ["2,,4", [2, 4, 5], [2, 4]],
        ["2,4.5", [2, 4, 5], [2]],
    ])(
        "pour %j avec les calendriers disponibles %j, retourne %j",
        (calendarsParam, availableCalendarIds, expected) => {
            expect(
                getSelectedCalendarIds(calendarsParam, availableCalendarIds)
            ).toEqual(expected);
        }
    );

});