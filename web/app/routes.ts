import {
    type RouteConfig,
    index,
    layout,
    route,
} from "@react-router/dev/routes";

export default [
    layout("layouts/main-layout.tsx", [
        index("routes/home.tsx"),
        route("calendar", "routes/calendar.tsx"),
    ]),
    route("resources/weather", "routes/resources/weather.ts"),
] satisfies RouteConfig;