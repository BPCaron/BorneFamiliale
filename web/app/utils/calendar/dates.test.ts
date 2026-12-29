import { describe, it, expect } from "vitest";
import { format } from "date-fns";
import { getWeekDays } from "./dates";


describe("getWeekDays", () => {

    it.each([
        ["2027-01-04", "2027-01-04", "2027-01-10"],
        ["2027-01-06", "2027-01-04", "2027-01-10"],
        ["2027-01-10", "2027-01-04", "2027-01-10"],
        ["2027-01-31", "2027-01-25", "2027-01-31"],
        ["2027-02-01", "2027-02-01", "2027-02-07"],
        ["2026-12-30", "2026-12-28", "2027-01-03"],
        ["2028-02-29", "2028-02-28", "2028-03-05"],                                                
    ])(
        "pour %s, retourne début %s et fin %s",
        (date, expectedStart, expectedEnd) => {
            const days = getWeekDays(date);

            expect(days).toHaveLength(7);

            expect(format(days[0], "yyyy-MM-dd")).toBe(expectedStart);

            expect(format(days[6], "yyyy-MM-dd")).toBe(expectedEnd);
        }
    );

});