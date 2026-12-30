import { getCalendars } from "../services/calendar.server";
import type { Route } from "./+types/home";

// Exécuté sur le serveur avant l'affichage de la page.
export async function loader() {
    const calendars = await getCalendars();
    return { calendars };
}

export default function Home({ loaderData }: Route.ComponentProps) {
    const { calendars } = loaderData;

    return (
        <div>
            <h1>Home</h1>
            
            {calendars.map((calendar) => (
                <div key={calendar.id} className="m-3">
                    <h2>{calendar.effective_name}</h2>
                    <p>{calendar.components}</p>
                    <p>{calendar.is_active ? "Active" : "Inactive"}</p>
                    <p>Last Sync: {calendar.last_sync}</p>
                </div>
            ))}
        </div>
    );
}

