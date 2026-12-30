import { getWeather } from "~/services/weather.server";

/**
 * Route de données appelée périodiquement par le composant Weather.
 * Une panne météo renvoie null plutôt qu'une erreur : elle ne doit pas
 * remplacer tout l'écran par la page d'erreur.
 */
export async function loader() {
    try {
        const weather = await getWeather();
        return { weather };
    } catch {
        return { weather: null };
    }
}