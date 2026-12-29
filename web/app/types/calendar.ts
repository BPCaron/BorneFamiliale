export interface Calendar {
    id: number;
    name: string;
    display_name: string;
    effective_name: string;
    components: string[];
    is_active: boolean;
    last_sync: string | null;
    color: string;
    text_color: string;
}

export interface CalendarEvent {
    id: number;
    calendar: number;
    title: string;
    location: string;
    description: string;
    start: string | null;
    end: string | null;
    start_date: string | null;
    end_date: string | null;
    is_all_day: boolean;
    is_recurring: boolean;
    recurrence_id: string;
}

export type CalendarView = "day" | "week" | "month";

export interface DateRange {
    start: string;
    end: string;
}