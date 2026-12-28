import type {
    Calendar,
    CalendarEvent,
    CalendarView,
} from "~/types/calendar";
import AppHeader from "~/components/layout/AppHeader";
import CalendarNavigation from "~/components/calendar/CalendarNavigation";
import CalendarViewSelector from "~/components/calendar/CalendarViewSelector";

import {
    Card,
    CardContent,
    CardDescription,
    CardHeader,
    CardTitle,
} from "~/components/ui/card";

interface CalendarBodyProps {
    events: CalendarEvent[];
    calendars: Calendar[];
    date: string;
    view: CalendarView;
    onNavigate: (direction: -1 | 1) => void;
    onToday: () => void;
    onViewChange: (view: CalendarView) => void;
}

export default function CalendarBody({
    events,
    calendars,
    date,
    view,
    onNavigate,
    onToday,
    onViewChange,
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