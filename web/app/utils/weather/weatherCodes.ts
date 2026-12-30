import {
    Sun,
    Moon,
    CloudSun,
    CloudMoon,
    Cloud,
    CloudFog,
    CloudDrizzle,
    CloudRain,
    CloudRainWind,
    CloudSnow,
    CloudHail,
    CloudLightning,
    HelpCircle,
    type LucideIcon,
} from "lucide-react";

/** Apparence d'un code météo, de jour et de nuit. */
interface WeatherCondition {
    description: string;
    dayIcon: LucideIcon;
    nightIcon: LucideIcon;
    dayColor: string;
    nightColor: string;
}

/** Apparence retenue après le choix entre jour et nuit. */
interface WeatherConditionResult {
    description: string;
    icon: LucideIcon;
    iconColor: string;
}

/** Codes météo WMO renvoyés par Open-Meteo, associés à une icône. */
export const WEATHER_CODES: Record<number, WeatherCondition> = {
    // Ciel
    0: {
        description: "Ciel dégagé",
        dayIcon: Sun,
        nightIcon: Moon,
        dayColor: "#EAB308",
        nightColor: "#818CF8",
    },
    1: {
        description: "Principalement dégagé",
        dayIcon: Sun,
        nightIcon: Moon,
        dayColor: "#EAB308",
        nightColor: "#818CF8",
    },
    2: {
        description: "Partiellement nuageux",
        dayIcon: CloudSun,
        nightIcon: CloudMoon,
        dayColor: "#D4A017",
        nightColor: "#818CF8",
    },
    3: {
        description: "Couvert",
        dayIcon: Cloud,
        nightIcon: Cloud,
        dayColor: "#94A3B8",
        nightColor: "#94A3B8",
    },

    // Brouillard
    45: {
        description: "Brouillard",
        dayIcon: CloudFog,
        nightIcon: CloudFog,
        dayColor: "#A1A1AA",
        nightColor: "#A1A1AA",
    },
    48: {
        description: "Brouillard givrant",
        dayIcon: CloudFog,
        nightIcon: CloudFog,
        dayColor: "#7CA8C4",
        nightColor: "#7CA8C4",
    },

    // Bruine
    51: {
        description: "Bruine légère",
        dayIcon: CloudDrizzle,
        nightIcon: CloudDrizzle,
        dayColor: "#60A5FA",
        nightColor: "#60A5FA",
    },
    53: {
        description: "Bruine modérée",
        dayIcon: CloudDrizzle,
        nightIcon: CloudDrizzle,
        dayColor: "#3B82F6",
        nightColor: "#3B82F6",
    },
    55: {
        description: "Bruine forte",
        dayIcon: CloudDrizzle,
        nightIcon: CloudDrizzle,
        dayColor: "#2563EB",
        nightColor: "#2563EB",
    },
    56: {
        description: "Bruine verglaçante légère",
        dayIcon: CloudHail,
        nightIcon: CloudHail,
        dayColor: "#22B8CF",
        nightColor: "#22B8CF",
    },
    57: {
        description: "Bruine verglaçante forte",
        dayIcon: CloudHail,
        nightIcon: CloudHail,
        dayColor: "#0891B2",
        nightColor: "#0891B2",
    },

    // Pluie
    61: {
        description: "Pluie légère",
        dayIcon: CloudRain,
        nightIcon: CloudRain,
        dayColor: "#60A5FA",
        nightColor: "#60A5FA",
    },
    63: {
        description: "Pluie modérée",
        dayIcon: CloudRain,
        nightIcon: CloudRain,
        dayColor: "#3B82F6",
        nightColor: "#3B82F6",
    },
    65: {
        description: "Pluie forte",
        dayIcon: CloudRain,
        nightIcon: CloudRain,
        dayColor: "#2563EB",
        nightColor: "#2563EB",
    },
    66: {
        description: "Pluie verglaçante légère",
        dayIcon: CloudHail,
        nightIcon: CloudHail,
        dayColor: "#22B8CF",
        nightColor: "#22B8CF",
    },
    67: {
        description: "Pluie verglaçante forte",
        dayIcon: CloudHail,
        nightIcon: CloudHail,
        dayColor: "#0891B2",
        nightColor: "#0891B2",
    },

    // Neige
    71: {
        description: "Neige légère",
        dayIcon: CloudSnow,
        nightIcon: CloudSnow,
        dayColor: "#7CB5D9",
        nightColor: "#7CB5D9",
    },
    73: {
        description: "Neige modérée",
        dayIcon: CloudSnow,
        nightIcon: CloudSnow,
        dayColor: "#509BCB",
        nightColor: "#509BCB",
    },
    75: {
        description: "Neige forte",
        dayIcon: CloudSnow,
        nightIcon: CloudSnow,
        dayColor: "#357EAE",
        nightColor: "#357EAE",
    },
    77: {
        description: "Neige en grains",
        dayIcon: CloudSnow,
        nightIcon: CloudSnow,
        dayColor: "#7CB5D9",
        nightColor: "#7CB5D9",
    },

    // Averses de pluie
    80: {
        description: "Averses légères",
        dayIcon: CloudRain,
        nightIcon: CloudRain,
        dayColor: "#60A5FA",
        nightColor: "#60A5FA",
    },
    81: {
        description: "Averses modérées",
        dayIcon: CloudRain,
        nightIcon: CloudRain,
        dayColor: "#3B82F6",
        nightColor: "#3B82F6",
    },
    82: {
        description: "Averses violentes",
        dayIcon: CloudRainWind,
        nightIcon: CloudRainWind,
        dayColor: "#2563EB",
        nightColor: "#2563EB",
    },

    // Averses de neige
    85: {
        description: "Averses de neige légères",
        dayIcon: CloudSnow,
        nightIcon: CloudSnow,
        dayColor: "#7CB5D9",
        nightColor: "#7CB5D9",
    },
    86: {
        description: "Averses de neige fortes",
        dayIcon: CloudSnow,
        nightIcon: CloudSnow,
        dayColor: "#357EAE",
        nightColor: "#357EAE",
    },

    // Orages
    95: {
        description: "Orage",
        dayIcon: CloudLightning,
        nightIcon: CloudLightning,
        dayColor: "#A855F7",
        nightColor: "#A855F7",
    },
    96: {
        description: "Orage avec grêle légère",
        dayIcon: CloudLightning,
        nightIcon: CloudLightning,
        dayColor: "#9333EA",
        nightColor: "#9333EA",
    },
    97: {
        description: "Orage violent",
        dayIcon: CloudLightning,
        nightIcon: CloudLightning,
        dayColor: "#7E22CE",
        nightColor: "#7E22CE",
    },
    99: {
        description: "Orage avec forte grêle",
        dayIcon: CloudLightning,
        nightIcon: CloudLightning,
        dayColor: "#7E22CE",
        nightColor: "#7E22CE",
    },
};

/** Icône et couleur d'un code. Un code inconnu donne un point d'interrogation. */
export function getWeatherCondition(weatherCode: number, isDay: boolean): WeatherConditionResult {
    const entry = WEATHER_CODES[weatherCode];

    if (!entry) {
        return {
        description: "Conditions inconnues",
        icon: HelpCircle,
        iconColor: "#EF4444",
        };
    }

    return {
        description: entry.description,
        icon: isDay ? entry.dayIcon : entry.nightIcon,
        iconColor: isDay ? entry.dayColor : entry.nightColor,
    };
}