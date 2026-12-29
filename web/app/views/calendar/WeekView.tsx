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

export default function WeekView({ date, today, events, calendars}: WeekViewProps) {
    const days = getWeekDays(date)
    const isToday = (day: Date) => format(day, "yyyy-MM-dd") === today;
    return (
        <div className="grid grid-cols-[64px_repeat(7,minmax(0,1fr))] mx-3 border border-border rounded-lg overflow-hidden">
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