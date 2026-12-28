import {
    getEvents,
    getCalendars,
} from "../services/calendar.server";
import type { Route } from "./+types/calendar";
import { useSearchParams } from "react-router";
import {
    getDateRange,
    isValidCalendarDate,
    isCalendarView,
    navigateDate
} from "~/utils/calendar/dates";

import type { CalendarView } from "~/types/calendar";

import CalendarBody from "../views/CalendarBody";

export async function loader({ request }: Route.LoaderArgs) {
    const url = new URL(request.url);

    const dateParam = url.searchParams.get("date");
    const viewParam = url.searchParams.get("view");

    const today = new Intl.DateTimeFormat("fr-CA", {
        timeZone: "America/Toronto",
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
    }).format(new Date());

    const date = dateParam && isValidCalendarDate(dateParam)
        ? dateParam
        : today;

    const view: CalendarView = isCalendarView(viewParam)
        ? viewParam
        : "week";

    const { start, end } = getDateRange(date, view);

    const [events, calendars] = await Promise.all([
        getEvents(start, end),
        getCalendars(),
    ]);

    return { events, calendars, date, view };
}

export default function CalendarRoute({
    loaderData,
}: Route.ComponentProps) {
    const [searchParams, setSearchParams] = useSearchParams();
    const { events, calendars, date, view } = loaderData;

    const handleNavigate = (direction: -1 | 1) => {
        const formattedNewDate = navigateDate(date, view, direction);
        const params = new URLSearchParams(searchParams);
        params.set("date", formattedNewDate);
        params.set("view", view);
        setSearchParams( params );
    };

    const handleToday = () => {
        const params = new URLSearchParams(searchParams);

        params.delete("date");
        params.set("view", view);

        setSearchParams( params );
    };

    const handleViewChange = (view: CalendarView) => {
        const params = new URLSearchParams(searchParams);
        params.set("view", view);
        params.set("date", date);
        setSearchParams( params );
    }


    return (
        <CalendarBody
            events={events}
            calendars={calendars}
            date={date}
            view={view}
            onNavigate={handleNavigate}
            onToday={handleToday}
            onViewChange={handleViewChange}
        />
    );
}