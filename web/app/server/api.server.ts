import axios from "axios";
import { DJANGO_API_URL } from "./env.server";

/**
 * Client HTTP vers l'API Django, utilisé côté serveur uniquement.
 * Le navigateur ne parle jamais directement à Django :
 * navigateur → serveur React Router (loader) → Django.
 */
export function createServerApi() {
    return axios.create({
        baseURL: DJANGO_API_URL,
        // En millisecondes : au-delà, axios lève une erreur.
        timeout: 10000,
    });
}