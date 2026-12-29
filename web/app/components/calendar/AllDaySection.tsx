import type { Calendar, CalendarEvent } from "~/types/calendar";
import { getAllDayEventLayout } from "~/utils/calendar/allDayLayout";
import { getContrastColor } from "~/utils/colors";


interface AllDaySectionProps {
    days: Date[];
    events: CalendarEvent[];
    calendars: Calendar[];
}


export default function AllDaySection({ days, events, calendars}: AllDaySectionProps) {
    const placements = getAllDayEventLayout(events, days);
    const rows = placements.map((placement) => placement.row);
    const rowCount = placements.length === 0 ? 0 : Math.max(...rows) + 1;
    return (
        <div
            className="grid"
            style={{
                gridTemplateColumns: `64px repeat(${days.length}, minmax(0, 1fr))`,
                gridTemplateRows: `repeat(${Math.max(1, rowCount)}, 32px)`,
            }}
        >
            <div
                className="flex items-center justify-center text-xs text-muted-foreground"
                style={{
                    gridColumn: 1,
                    gridRow: "1 / -1",
                }}
            >
                Toute la journée
            </div>                        
            {days.map((day, index) => (
                <div
                    className="border-l border-border z-0"
                    style={{
                        gridColumn: `${index + 2} / span 1`,
                        gridRow: "1 / -1"
                    }}>
                </div>
            ))}
            {placements.map((placement) => {
                const calendar = calendars.find((calendar) => calendar.id === placement.event.calendar);
                const backgroundColor = calendar?.color || "#CBD5E1";
                const textColor = calendar?.text_color || getContrastColor(backgroundColor);
                return (
                    <div 
                        key={`${placement.event.id}-${placement.event.recurrence_id ?? ""}`}
                        className="mx-0.5 my-0.5 flex min-w-0 items-center rounded border px-1 text-xs z-10"
                        style={{
                            gridColumn: `${placement.startIndex + 2} / span ${placement.span}`,
                            gridRow: placement.row + 1,
                            backgroundColor,
                            borderColor: `color-mix(in srgb, ${backgroundColor} 80%, black 20%)`,
                            color: textColor,
                        }}
                    >
                        <span className="truncate">
                            {placement.event.title}
                        </span>
                    </div>
                )
            })}
        </div>
    )
}

