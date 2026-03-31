/**
 * src/api/client.js — Axios client pointing at the FastAPI backend.
 */
import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_URL || "";

const client = axios.create({ baseURL: BASE_URL });

// POC Mode: No authentication required.
// Backend processes all requests as "doctor-1".

export default client;
