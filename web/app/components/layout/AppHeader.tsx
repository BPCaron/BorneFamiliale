import type { ReactNode } from "react";
import Clock from "~/components/layout/Clock";
import Weather from "~/components/layout/Weather";

interface AppHeaderProps {
    center?: ReactNode;
    right?: ReactNode;
}

export default function AppHeader({
    center,
    right,
}: AppHeaderProps) {
    return (
        <header className="grid min-h-16 shrink-0 grid-cols-[1fr_auto_1fr] items-center gap-4 border-b px-4">

            <div className="flex items-end gap-6 justify-self-start">
                <Clock />
                <Weather />
            </div>

            <div className="justify-self-center">
                {center}
            </div>

            <div className="justify-self-end">
                {right}
            </div>

        </header>
    );
}