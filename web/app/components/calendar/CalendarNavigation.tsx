import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "~/components/ui/button";
import { getPeriodLabel } from "~/utils/calendar/dates";
import type { CalendarView } from "~/types/calendar";

interface CalendarNavigationProps {
    date: string;
    view: CalendarView;
    onNavigate: (direction: -1 | 1) => void;
    onToday: () => void;
}

/** Flèches et titre de la période. Toucher le titre ramène à aujourd'hui. */
export default function CalendarNavigation({
    date,
    view,
    onNavigate,
    onToday,
}: CalendarNavigationProps) {
    return (
        <div className="flex items-center justify-center gap-2">

            <Button
                variant="ghost"
                size="icon"
                aria-label="Période précédente"
                onClick={() => onNavigate(-1)}
            >
                <ChevronLeft />
            </Button>

            <Button
                variant="ghost"
                onClick={onToday}
                title="Revenir à aujourd'hui"
            >
                {getPeriodLabel(date, view)}
            </Button>

            <Button
                variant="ghost"
                size="icon"
                aria-label="Période suivante"
                onClick={() => onNavigate(1)}
            >
                <ChevronRight />
            </Button>

        </div>
    );
}