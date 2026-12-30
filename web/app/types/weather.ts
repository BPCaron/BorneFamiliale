/** Météo renvoyée par l'API Django (weather/serializers.py). */
export interface Weather {
    location: string;
    temperature: number;
    feels_like: number;
    /** Code météo WMO, traduit dans utils/weather/weatherCodes.ts. */
    weather_code: number;
    is_day: boolean;
    time: string;
    timezone: string;
    /** Vrai si Open-Meteo est injoignable : ce sont les dernières données connues. */
    is_stale: boolean;
}