import { useEffect } from "react";
import { useFetcher } from "react-router";
import type { loader } from "~/routes/resources/weather";
import { getWeatherCondition } from "~/utils/weather/weatherCodes";
import { LoaderCircle, TriangleAlert } from "lucide-react";

/** Météo actuelle, redemandée chaque minute. */
export default function Weather() {
    // useFetcher appelle un loader sans changer de page ni d'URL.
    const fetcher = useFetcher<typeof loader>();
    const { load } = fetcher;

    useEffect(() => {
        load("/resources/weather");

        // Une fois par minute suffit : Django garde la météo en cache 15 minutes
        // et n'appelle donc pas Open-Meteo à chaque fois.
        const interval = setInterval(() => {
            load("/resources/weather");
        }, 60_000);

        return () => clearInterval(interval);
    }, [load]);

    const weather = fetcher.data?.weather;
    // undefined = pas encore de réponse ; weather null = réponse sans météo.
    const isInitialLoading = fetcher.data === undefined;

    // -1 n'existe pas dans les codes : il donne l'icône « inconnu ».
    const condition = getWeatherCondition(
        weather?.weather_code ?? -1,
        weather?.is_day ?? true,
    );

    const Icon = isInitialLoading ? LoaderCircle : condition.icon;

    const iconColor = isInitialLoading
        ? "#94A3B8"
        : condition.iconColor;

    return (
        <div className="flex flex-col">
            <div className="text-sm text-muted-foreground leading-none">
                {weather?.location ?? "Météo"}
            </div>

            <div className="flex items-center gap-2">
                <Icon
                    className={`size-6 ${isInitialLoading ? "animate-spin" : ""}`}
                    color={iconColor}
                />

                <span className="text-2xl font-semibold tabular-nums">
                    {weather ? `${Math.round(weather.temperature)} °C` : "— °C"}
                </span>

                {weather?.is_stale && (
                    <TriangleAlert
                        className="size-4 text-amber-500"
                        aria-label="Données météo périmées"
                    />
                )}
            </div>
        </div>
    );
}