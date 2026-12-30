import { format, isWeekend } from "date-fns";
import { frCA } from "date-fns/locale";


interface CalendarDayHeaderProps {
    date: Date;
    isToday: boolean;
}

/** En-tête d'une colonne : jour abrégé et numéro, encerclé si c'est aujourd'hui. */
export default function CalendarDayHeader({ date, isToday }: CalendarDayHeaderProps) {
    return (
        <div className={`flex flex-col items-center py-2 gap-1 border-l border-b border-border ${isWeekend(date) ? "bg-muted/30" : "bg-background"}`}>
            <span className="text-sm text-muted-foreground">
                {format(date, "EEE", { locale: frCA })}
            </span>
            <span className={`flex size-8 items-center justify-center text-lg font-semibold ${isToday ? "rounded-full bg-primary text-primary-foreground" : ""}`}>
                {format(date, "d")}
            </span>
        </div>
    )
}


