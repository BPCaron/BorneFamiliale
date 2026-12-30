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
import { getEventCalendars, getSelectedCalendarIds } from "~/utils/calendar/filters";

import type { CalendarView } from "~/types/calendar";

import CalendarBody from "../views/CalendarBody";

/**
 * Prépare les données du calendrier, côté serveur.
 *
 * L'état de la page vit dans l'URL : ?date=2027-01-12&view=week&calendars=1,4
 * Chaque changement de paramètre relance ce loader, donc recharge les
 * événements. Un paramètre absent ou invalide prend une valeur par défaut.
 */
export async function loader({ request }: Route.LoaderArgs) {
    const url = new URL(request.url);

    const dateParam = url.searchParams.get("date");
    const viewParam = url.searchParams.get("view");
    const calendarsParam = url.searchParams.get("calendars");

    // Le format fr-CA donne AAAA-MM-JJ. Le fuseau est fixé pour que « aujourd'hui »
    // soit celui de la famille, même si le serveur est en UTC.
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

    const calendars = await getCalendars();

    const availableCalendarIds = getEventCalendars(calendars).map((calendar) => calendar.id);
    const selectedCalendarIds = getSelectedCalendarIds(calendarsParam, availableCalendarIds)

    // "end" est exclu : une semaine va du lundi au lundi suivant.
    const { start, end } = getDateRange(date, view);

    const events = selectedCalendarIds.length === 0 ? [] : await getEvents(start, end, selectedCalendarIds);

    return { events, calendars, date, view, selectedCalendarIds, today };
}

/**
 * Relie l'URL à l'affichage. Les fonctions handle... ne modifient aucun état
 * local : elles changent l'URL, et le loader fournit les nouvelles données.
 */
export default function CalendarRoute({
    loaderData,
}: Route.ComponentProps) {
    const [searchParams, setSearchParams] = useSearchParams();
    const { events, calendars, date, view, selectedCalendarIds, today } = loaderData;

    const handleNavigate = (direction: -1 | 1) => {
        const formattedNewDate = navigateDate(date, view, direction);
        const params = new URLSearchParams(searchParams);
        params.set("date", formattedNewDate);
        params.set("view", view);
        setSearchParams( params );
    };

    // Sans paramètre "date", le loader utilise la date du jour.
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

    const handleToggleCalendar = (calendarId: number) => {
        const params = new URLSearchParams(searchParams);

        const newSelectedIds = selectedCalendarIds.includes(calendarId)
            ? selectedCalendarIds.filter((id) => id !== calendarId)
            : [...selectedCalendarIds, calendarId];

        params.set("view", view);
        params.set("date", date);
        params.set("calendars", newSelectedIds.join(","));

        setSearchParams(params);
    };

    const handleToggleAll = (selectAll: boolean) => {
        const params = new URLSearchParams(searchParams);

        // Paramètre absent = tous les calendriers ; paramètre vide = aucun.
        if (selectAll) {
            params.delete("calendars");
        } else {
            params.set("calendars", "");
        }

        params.set("view", view);
        params.set("date", date);

        setSearchParams(params);
    };


    return (
        <CalendarBody
            events={events}
            calendars={calendars}
            date={date}
            view={view}
            today={today}
            onNavigate={handleNavigate}
            onToday={handleToday}
            onViewChange={handleViewChange}
            selectedCalendarIds={selectedCalendarIds}
            onToggleCalendar={handleToggleCalendar}
            onToggleAll={handleToggleAll}
        />
    );
}