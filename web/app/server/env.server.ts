/*
 * Le suffixe ".server" garantit que ce fichier n'est jamais envoyé au
 * navigateur : l'adresse de Django reste connue du serveur Node seulement.
 */
const djangoApiUrl = process.env.DJANGO_API_URL;

// Échouer dès le démarrage est plus clair qu'une erreur réseau plus tard.
if (!djangoApiUrl) {
    throw new Error("La variable DJANGO_API_URL est manquante.");
}

export const DJANGO_API_URL = djangoApiUrl;