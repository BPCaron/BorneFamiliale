import { useState, useEffect } from 'react';
import { ClockIcon } from "lucide-react";

/** Date et heure, mises à jour chaque seconde. */
export default function Clock() {
    // null au premier rendu : le serveur et le navigateur n'ont pas la même
    // heure, et React signalerait un HTML différent (erreur d'hydratation).
    const [now, setNow] = useState<Date | null>(null);

    // useEffect ne s'exécute que dans le navigateur, après l'affichage.
    useEffect(() => {
        setNow(new Date());

        const interval = setInterval(() => {
            setNow(new Date());
        }, 1000);

        // Nettoyage : arrête la minuterie quand le composant disparaît.
        return () => {
            clearInterval(interval);
        };
    // [] : l'effet n'est lancé qu'une fois.
    }, []);

    const formattedDate = now?.toLocaleDateString('fr-CA', {
            timeZone: "America/Toronto",
            weekday: 'long',
            year: 'numeric',
            month: 'long',
            day: 'numeric'
        });

    const formattedTime = now?.toLocaleTimeString('fr-CA', {
            timeZone: "America/Toronto",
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