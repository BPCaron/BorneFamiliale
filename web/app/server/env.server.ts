const djangoApiUrl = process.env.DJANGO_API_URL;

if (!djangoApiUrl) {
    throw new Error("La variable DJANGO_API_URL est manquante.");
}

export const DJANGO_API_URL = djangoApiUrl;