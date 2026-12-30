import { Button } from "~/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "~/components/ui/dropdown-menu"
import { CalendarDays, ChevronDown } from "lucide-react";
import type { CalendarView } from "~/types/calendar"
import { isCalendarView } from "~/utils/calendar/dates"

interface CalendarViewSelectorProps {
    view: CalendarView;
    onViewChange: (view: CalendarView) => void;
}


/** Menu déroulant : jour, semaine ou mois. */
export default function CalendarViewSelector({
    view,
    onViewChange,
}: CalendarViewSelectorProps) {
    const viewLabels: Record<CalendarView, string> = {
            day: "Jour",
            week: "Semaine",
            month: "Mois",
        };
    return (
        <DropdownMenu>
        <DropdownMenuTrigger render={<Button variant="outline">
                <CalendarDays />
                {viewLabels[view]}
                <ChevronDown />
            </Button>} />
        <DropdownMenuContent className="w-32">
            <DropdownMenuGroup>
            <DropdownMenuLabel>Vue du calendrier</DropdownMenuLabel>
            <DropdownMenuRadioGroup value={view} onValueChange={(value) => {
                    // Le menu renvoie une valeur non typée : on la valide.
                    if (isCalendarView(value)) {
                        onViewChange(value);
                }}}>
                <DropdownMenuRadioItem value="day">Jour</DropdownMenuRadioItem>
                <DropdownMenuRadioItem value="week">Semaine</DropdownMenuRadioItem>
                <DropdownMenuRadioItem value="month">Mois</DropdownMenuRadioItem>
            </DropdownMenuRadioGroup>
            </DropdownMenuGroup>
        </DropdownMenuContent>
        </DropdownMenu>
    )
}


