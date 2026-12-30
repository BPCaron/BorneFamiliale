import { Outlet } from "react-router";
import AppSidebar from "~/components/layout/AppSidebar";

/**
 * Gabarit des pages : barre latérale fixe et contenu à droite.
 * h-dvh + overflow-hidden bloquent la hauteur à celle de l'écran ; seule la
 * zone <main> défile.
 */
export default function MainLayout() {
    return (
        <div className="flex h-dvh overflow-hidden bg-background text-foreground">

            <AppSidebar />

            <main className="min-w-0 flex-1 overflow-y-auto">
                <Outlet />
            </main>

        </div>
    );
}