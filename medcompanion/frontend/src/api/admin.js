/**
 * src/api/admin.js — Admin specific API calls.
 */
import client from "./client";

export const resetDatabase = () =>
  client.post("/api/admin/reset-database").then((r) => r.data);
