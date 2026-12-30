import { format } from "date-fns";
import { getWeekDays } from "~/utils/calendar/dates";
import CalendarDayHeader from "~/components/calendar/CalendarDayHeader";
import type { Calendar, CalendarEvent } from "~/types/calendar";
import AllDaySection from "~/components/calendar/AllDaySection";


interface WeekViewProps {
    date: string;
    today: string;
    events: CalendarEvent[];
    calendars: Calendar[];
}

/**
 * Grille de la semaine : en-têtes des jours et événements d'une journée
 * entière. Les événements avec heures n'y sont pas encore placés.
 */
export default function WeekView({ date, today, events, calendars}: WeekViewProps) {
    const days = getWeekDays(date)
    // Comparaison en texte : "today" vient du serveur, au fuseau de Toronto.
    const isToday = (day: Date) => format(day, "yyyy-MM-dd") === today;
    return (
        <div className="grid grid-cols-[64px_repeat(7,minmax(0,1fr))] mx-3 border border-border rounded-lg overflow-hidden">
            {/* Coin vide au-dessus de la colonne des libellés. */}
            <div />

            {days.map((day) => (
                <CalendarDayHeader
                    key={format(day, "yyyy-MM-dd")}
                    date={day}
                    isToday={isToday(day)}
                />
            ))}

            <div className="col-span-full border-y border-border">
                <AllDaySection
                    days={days}
                    events={events}
                    calendars={calendars}
                />
            </div>
        </div>
    );
}