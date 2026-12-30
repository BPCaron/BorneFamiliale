import {
    NavLink,
} from "react-router";

import {
    House,
    CalendarDays,
    ShoppingBasket,
    ListChecks,
    Utensils,
    BookOpen,
    Images,
    Settings,
} from "lucide-react";

// Menu prévu à terme. Le filtre plus bas ne montre que les pages existantes.
const navigationItems = [
    { label: "Accueil", to: "/", icon: House },
    { label: "Calendrier", to: "/calendar", icon: CalendarDays },
    { label: "Épicerie", to: "/groceries", icon: ShoppingBasket },
    { label: "Tâches", to: "/tasks", icon: ListChecks },
    { label: "Repas", to: "/meals", icon: Utensils },
    { label: "Recettes", to: "/recipes", icon: BookOpen },
    { label: "Photos", to: "/photos", icon: Images },
];


export default function AppSidebar() {
    return (
        <aside className="flex w-[76px] shrink-0 flex-col border-r bg-muted/40 p-2">

            <nav className="flex flex-col gap-2">
                {navigationItems
                    // À compléter quand une nouvelle page est créée.
                    .filter((item) =>
                        ["/", "/calendar"].includes(item.to)
                    )
                    .map((item) => (
                        <NavLink
                            key={item.to}
                            to={item.to}
                            // Sans "end", Accueil serait actif partout : toute URL commence par "/".
                            end={item.to === "/"}
                            className={({ isActive }) =>
                                `flex min-h-14 flex-col items-center
                                justify-center gap-1 rounded-lg
                                transition-colors
                                ${isActive
                                    ? "bg-primary/10 text-primary"
                                    : "text-muted-foreground hover:bg-muted"
                                }`
                            }
                        >
                            <item.icon size={24} />

                            <span className="text-[10px] font-medium">
                                {item.label}
                            </span>
                        </NavLink>
                    ))}
            </nav>

        </aside>
    );
}