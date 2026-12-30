import type { Calendar } from "~/types/calendar";
import { Button } from "~/components/ui/button";
import { getEventCalendars } from "~/utils/calendar/filters";
import { getContrastColor } from "~/utils/colors";
import { CircleCheck, Circle, ListChecks, ListX } from "lucide-react";

interface CalendarLegendProps {
    calendars: Calendar[];
    selectedCalendarIds: number[];
    onToggleCalendar: (calendarId: number) => void;
    onToggleAll: (selectAll: boolean) => void;
}

/**
 * Légende cliquable : chaque bouton affiche ou masque un calendrier.
 * La sélection appartient à la route (dans l'URL) ; ce composant ne fait que
 * l'afficher et signaler les clics.
 */
export default function CalendarLegend({ calendars, selectedCalendarIds, onToggleCalendar, onToggleAll }: CalendarLegendProps) {
    const activeCalendars = getEventCalendars(calendars);
    const isSelectedCalendar = (calendarId: number) => selectedCalendarIds.includes(calendarId);
    const allSelected = activeCalendars.length > 0 &&
        activeCalendars.every(
            (calendar) => selectedCalendarIds.includes(calendar.id)
        );
    return (
        <div className="flex flex-wrap gap-2">
            {activeCalendars.map((calendar) => (
                
                <Button
                    key={calendar.id}
                    size="sm"
                    className="flex items-center gap-2 rounded-md border"
                    style={{
                        backgroundColor: isSelectedCalendar(calendar.id)
                            ? calendar.color
                            : "transparent",
                        borderColor: `color-mix(in srgb, ${calendar.color} 80%, black 20%)`,
                        color: isSelectedCalendar(calendar.id) ? calendar.text_color || getContrastColor(calendar.color) : "var(--foreground)",
                    }}
                    aria-pressed={isSelectedCalendar(calendar.id)}
                    onClick={() => onToggleCalendar(calendar.id)}
                >
                    {isSelectedCalendar(calendar.id) ? <CircleCheck className="size-4" /> : <Circle className="size-4" />}
                    {calendar.effective_name}
                </Button>
            ))}
            <Button
                size="sm"
                className="flex items-center gap-2 rounded-md bg-slate-500 text-white hover:bg-slate-600"
                onClick={() => onToggleAll(!allSelected)}
                disabled={activeCalendars.length === 0}
                >
                    {allSelected ? <ListX className="size-4" /> : <ListChecks className="size-4" />}
                    {allSelected ? "Aucun" : "Tous"}
            </Button>
        </div>
    )
}
