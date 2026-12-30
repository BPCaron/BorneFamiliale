import {
    type RouteConfig,
    index,
    layout,
    route,
} from "@react-router/dev/routes";

/*
 * Table des routes de l'application.
 * - layout(...) : gabarit partagé (barre latérale) autour de ses pages.
 * - "resources/weather" : route sans page. Elle ne renvoie que des données,
 *   lues par le composant Weather.
 */
export default [
    layout("layouts/main-layout.tsx", [
        index("routes/home.tsx"),
        route("calendar", "routes/calendar.tsx"),
    ]),
    route("resources/weather", "routes/resources/weather.ts"),
] satisfies RouteConfig;