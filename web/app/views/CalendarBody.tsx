import type {
    Calendar,
    CalendarEvent,
    CalendarView,
} from "~/types/calendar";
import AppHeader from "~/components/layout/AppHeader";
import CalendarNavigation from "~/components/calendar/CalendarNavigation";
import CalendarViewSelector from "~/components/calendar/CalendarViewSelector";
import CalendarLegend from "~/components/calendar/CalendarLegend";
import {
    Card,
    CardContent,
    CardDescription,
    CardHeader,
    CardTitle,
} from "~/components/ui/card";
import WeekView from "~/views/calendar/WeekView";

interface CalendarBodyProps {
    events: CalendarEvent[];
    calendars: Calendar[];
    date: string;
    view: CalendarView;
    today: string;
    onNavigate: (direction: -1 | 1) => void;
    onToday: () => void;
    onViewChange: (view: CalendarView) => void;
    selectedCalendarIds: number[];
    onToggleCalendar: (calendarId: number) => void;
    onToggleAll: (selectAll: boolean) => void;
}

/** Assemble la page du calendrier : en-tête, légende et vue choisie. */
export default function CalendarBody({
    events,
    calendars,
    date,
    view,
    today,
    onNavigate,
    onToday,
    onViewChange,
    selectedCalendarIds,
    onToggleCalendar,
    onToggleAll,
}: CalendarBodyProps) {
    return (
        <div>
            <AppHeader
                center={
                    <CalendarNavigation
                        date={date}
                        view={view}
                        onNavigate={onNavigate}
                        onToday={onToday}
                    />
                }
                right={
                    <CalendarViewSelector
                        view={view}
                        onViewChange={onViewChange}
                    />
                }
            />
            <div className="my-4 flex justify-center">
                <CalendarLegend calendars={calendars} selectedCalendarIds={selectedCalendarIds} onToggleCalendar={onToggleCalendar} onToggleAll={onToggleAll}/>
            </div>
            {view === "week" && (
                <WeekView
                    date={date}
                    today={today}
                    events={events}
                    calendars={calendars}
                />
            )}
            
            {/* Liste brute de tous les événements, dans toutes les vues. C'est le seul
                    affichage des événements avec heures, et des vues jour et mois. */}
            {events.map((event) => {
                const backgroundColor = calendars.find(
                    (calendar) => calendar.id === event.calendar
                )?.color ?? "#ffffff";

                return (
                    <Card
                        key={`${event.id}-${event.recurrence_id}`}
                        className="m-3"
                        style={{ backgroundColor }}
                    >
                        <CardHeader>
                            <CardTitle>{event.title}</CardTitle>
                            <CardDescription>
                                {event.description}
                            </CardDescription>
                        </CardHeader>

                        <CardContent>
                            <p>
                                Date: {event.is_all_day
                                    ? event.start_date
                                    : event.start}
                            </p>
                        </CardContent>
                    </Card>
                );
            })}
        </div>
    );
}