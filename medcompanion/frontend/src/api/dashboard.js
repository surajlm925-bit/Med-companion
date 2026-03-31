/**
 * src/api/dashboard.js — Dashboard overview API call.
 */
import client from "./client";

export const getDashboardOverview = () =>
  client.get("/api/dashboard/overview").then((r) => r.data);
