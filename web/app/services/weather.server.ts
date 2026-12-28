import { createServerApi } from "../server/api.server";
import type { Weather } from "../types/weather";

export async function getWeather(): Promise<Weather> {
    const api = createServerApi();
    const response = await api.get<Weather>("/weather/current/");
    return response.data;
}