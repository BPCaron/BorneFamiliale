interface RGB {
    r: number;
    g: number;
    b: number;
}

/** "#CBD5E1" → { r: 203, g: 213, b: 225 } */
function hexToRgb(hex: string): RGB {
    const r = parseInt(hex.slice(1, 3), 16);
    const g = parseInt(hex.slice(3, 5), 16);
    const b = parseInt(hex.slice(5, 7), 16);
    return { r, g, b };
}

/*
 * Les deux fonctions suivantes appliquent les formules du WCAG (normes
 * d'accessibilité du Web). Les constantes viennent de cette norme.
 */

/** Convertit une composante 0-255 en intensité lumineuse réelle, de 0 à 1. */
function linearizeChannel(channel: number): number {
    const value = channel / 255;

    return value <= 0.04045
        ? value / 12.92
        : Math.pow((value + 0.055) / 1.055, 2.4);
}


/** Luminosité perçue : 0 = noir, 1 = blanc. L'œil est plus sensible au vert. */
function getLuminance(hex: string): number {
    const { r, g, b } = hexToRgb(hex);

    const linearR = linearizeChannel(r);
    const linearG = linearizeChannel(g);
    const linearB = linearizeChannel(b);

    return 0.2126 * linearR + 0.7152 * linearG + 0.0722 * linearB;
}

/** Choisit le texte noir ou blanc, selon le plus lisible sur ce fond. */
export function getContrastColor(backgroundColor: string): string {
    const luminance = getLuminance(backgroundColor);
    const contrastBlack = (luminance + 0.05) / (0.05);
    const contrastWhite = (1.05) / (luminance + 0.05);
    
    return contrastBlack > contrastWhite ? "#000000" : "#FFFFFF";
}