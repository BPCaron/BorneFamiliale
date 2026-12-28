import { useState, useEffect } from 'react';
import { ClockIcon } from "lucide-react";

export default function Clock() {
    const [now, setNow] = useState<Date | null>(null);

    useEffect(() => {
        setNow(new Date());

        const interval = setInterval(() => {
            setNow(new Date());
        }, 1000);

        return () => {
            clearInterval(interval);
        };
    }, []);

    const formattedDate = now?.toLocaleDateString('fr-CA', {
            timeZone: "America/Toronto",
            weekday: 'long',
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });

    const formattedTime = now?.toLocaleTimeString('fr-CA', {
            hour: '2-digit',
            minute: '2-digit',
        });

    return (
        <div className="flex flex-col">
            <div className="text-sm text-muted-foreground flex items-center space-x-2 leading-none first-letter:uppercase">
                {formattedDate}
            </div>
            <div className="flex items-center space-x-2 text-2xl font-semibold tabular-nums">
                <ClockIcon />
                <span>{formattedTime}</span>
            </div>
        </div>
    )
}