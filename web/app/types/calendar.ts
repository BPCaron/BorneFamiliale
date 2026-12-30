// Ces types décrivent le JSON de l'API Django (calendars/serializers.py).
// Un champ modifié là-bas doit l'être ici aussi.

export interface Calendar {
    id: number;
    name: string;
    display_name: string;
    /** Nom à afficher : display_name s'il est rempli, sinon name. */
    effective_name: string;
    /** Contenu accepté : "VEVENT" (événements), "VTODO" (rappels). */
    components: string[];
    is_active: boolean;
    last_sync: string | null;
    /** Couleur de fond, au format #RRGGBB. */
    color: string;
    /** Vide = couleur de texte choisie automatiquement (getContrastColor). */
    text_color: string;
}

/**
 * Un événement utilise l'une de ces deux paires, jamais les deux :
 * - avec heures : start / end (date et heure ISO) ;
 * - journée entière : start_date / end_date (AAAA-MM-JJ, fin exclue).
 */
export interface CalendarEvent {
    /** Partagé par toutes les occurrences d'une série : non unique à l'écran. */
    id: number;
    /** Id du calendrier. */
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
    /** Identifie l'occurrence dans sa série. Vide pour un événement simple. */
    recurrence_id: string;
}

export type CalendarView = "day" | "week" | "month";

/** Période en AAAA-MM-JJ : start est inclus, end est exclu. */
export interface DateRange {
    start: string;
    end: string;
}