/**
 * src/api/alerts.js — Alerts API calls to FastAPI backend.
 */
import client from "./client";

export const getAlerts = () => client.get("/api/alerts").then((r) => r.data);

export const markAlertRead = (alertId) =>
  client.put(`/api/alerts/${alertId}/read`).then((r) => r.data);

export const markAllAlertsRead = () =>
  client.post("/api/alerts/mark-all-read").then((r) => r.data);
