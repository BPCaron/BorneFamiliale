import axios from "axios";
import { DJANGO_API_URL } from "./env.server";

export function createServerApi() {
    return axios.create({
        baseURL: DJANGO_API_URL,
        timeout: 10000,
    });
}