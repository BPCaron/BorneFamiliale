import type { ReactNode } from "react";
import Clock from "~/components/layout/Clock";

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

            <div className="justify-self-start">
                <Clock />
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