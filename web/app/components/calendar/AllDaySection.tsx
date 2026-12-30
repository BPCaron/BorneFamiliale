import type { Calendar, CalendarEvent } from "~/types/calendar";
import { getAllDayEventLayout } from "~/utils/calendar/allDayLayout";
import { getContrastColor } from "~/utils/colors";


interface AllDaySectionProps {
    days: Date[];
    events: CalendarEvent[];
    calendars: Calendar[];
}


/**
 * Bandeau des événements d'une journée entière.
 *
 * Grille CSS : la colonne 1 (64 px) porte le libellé, puis une colonne par
 * jour. Les lignes de grille commencent à 1, d'où le « + 2 » pour passer de
 * l'index d'un jour (0-6) à sa colonne.
 */
export default function AllDaySection({ days, events, calendars}: AllDaySectionProps) {
    const placements = getAllDayEventLayout(events, days);
    const rows = placements.map((placement) => placement.row);
    // Math.max() sans argument donnerait -Infinity, d'où le cas à part.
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
            {/* Bordures verticales : une cellule vide par jour, derrière les événements. */}
            {days.map((day, index) => (
                <div
                    className="border-l border-border z-0"
                    style={{
                        gridColumn: `${index + 2} / span 1`,
                        gridRow: "1 / -1"
                    }}>
                </div>
            ))}
            {/* Les événements, placés par-dessus grâce à z-10. */}
            {placements.map((placement) => {
                const calendar = calendars.find((calendar) => calendar.id === placement.event.calendar);
                const backgroundColor = calendar?.color || "#CBD5E1";
                const textColor = calendar?.text_color || getContrastColor(backgroundColor);
                return (
                    <div 
                        // L'id seul se répète pour les occurrences d'une même série.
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

