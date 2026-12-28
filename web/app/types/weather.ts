export interface Weather {
    location: string;
    temperature: number;
    feels_like: number;
    weather_code: number;
    is_day: boolean;
    time: string;
    timezone: string;
    is_stale: boolean;
}