import { Outlet } from "react-router";
import AppSidebar from "~/components/layout/AppSidebar";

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