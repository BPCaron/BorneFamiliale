import { createServerApi } from "../server/api.server";
import type { Weather } from "../types/weather";

/** Météo actuelle. Lève une erreur si Django répond 404 ou 503. */
export async function getWeather(): Promise<Weather> {
    const api = createServerApi();
    const response = await api.get<Weather>("/weather/current/");
    return response.data;
}