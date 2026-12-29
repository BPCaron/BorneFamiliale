import { describe, it, expect } from "vitest";
import { getSelectedCalendarIds } from "./filters";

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