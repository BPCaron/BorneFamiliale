import { getWeather } from "~/services/weather.server";

export async function loader() {
    try {
        const weather = await getWeather();
        return { weather };
    } catch {
        return { weather: null };
    }
}