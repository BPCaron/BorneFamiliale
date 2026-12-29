import {
    parseISO,
    startOfWeek,
    startOfMonth,
    addDays,
    addMonths,
    format,
    isValid
} from "date-fns";
import { frCA } from "date-fns/locale";

import type { DateRange, CalendarView } from "~/types/calendar";


export function isValidCalendarDate(
    value: string | null,
): boolean {
    if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) {
        return false;
    }

    return isValid(parseISO(value));
}

export function isCalendarView(
    value: string | null,
): value is CalendarView {
    return value === "day"
        || value === "week"
        || value === "month";
}


export function getWeekRange(date: string): DateRange {
    const parsedDate = parseISO(date);
    const start = startOfWeek(parsedDate, { weekStartsOn: 1 });
    const end = addDays(start, 7);
    return {
        start: format(start, "yyyy-MM-dd"),
        end: format(end, "yyyy-MM-dd"),
    };
}

export function getDayRange(date: string): DateRange {
    const parsedDate = parseISO(date);
    const start = parsedDate;
    const end = addDays(start, 1);
    return {
        start: format(start, "yyyy-MM-dd"),
        end: format(end, "yyyy-MM-dd"),
    };
}

export function getMonthRange(date: string): DateRange {
    const parsedDate = parseISO(date);
    const start = startOfMonth(parsedDate);
    const end = addMonths(start, 1);
    return {
        start: format(start, "yyyy-MM-dd"),
        end: format(end, "yyyy-MM-dd"),
    };
}

export function getDateRange(
    date: string,
    view: CalendarView,
): DateRange {
    switch (view) {
        case "day":
            return getDayRange(date);
        case "week":
            return getWeekRange(date);
        case "month":
            return getMonthRange(date);
        default:
            throw new Error(`Unsupported view: ${view}`);
    }
}

export function navigateDate(
    date: string,
    view: CalendarView,
    direction: -1 | 1,
): string {
    const parsedDate = parseISO(date);
    switch (view) {
        case "day":
            return format(addDays(parsedDate, direction), "yyyy-MM-dd");
        case "week":
            return format(addDays(parsedDate, direction * 7), "yyyy-MM-dd");
        case "month":
            return format(addMonths(parsedDate, direction), "yyyy-MM-dd");
        default:
            throw new Error(`Unsupported view: ${view}`);
    } 
}

export function getPeriodLabel(
    date: string,
    view: CalendarView,
): string {
    switch (view) {
        case "day":
            return format(parseISO(date), "d MMMM yyyy", { locale: frCA });
        case "week": {
            const { start, end } = getWeekRange(date);
            const startDate = parseISO(start);
            const endDate = addDays(parseISO(end), -1);

            if (startDate.getFullYear() !== endDate.getFullYear()) {
                return `${format(startDate, "d MMMM yyyy", { locale: frCA })} – ${format(endDate, "d MMMM yyyy", { locale: frCA })}`;
            }

            if (startDate.getMonth() === endDate.getMonth()) {
                return `${format(startDate, "d", { locale: frCA })} – ${format(endDate, "d MMMM yyyy", { locale: frCA })}`;
            }

            return `${format(startDate, "d MMMM", { locale: frCA })} – ${format(endDate, "d MMMM yyyy", { locale: frCA })}`;
        }
        case "month":
            return format(parseISO(date), "MMMM yyyy", { locale: frCA });
        default:
            throw new Error(`Unsupported view: ${view}`);
    }   
}

export function getWeekDays(date: string): Date[] {
    const { start } = getWeekRange(date);
    const weekStart = parseISO(start);

    return Array.from({ length: 7 }, (_, index) => {
        return addDays(weekStart, index);

    });
}
