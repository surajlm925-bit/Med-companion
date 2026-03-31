/**
 * src/api/agent.js — AI agent API calls.
 */
import client from "./client";

export const analyzePrescription = (imageBase64) =>
  client
    .post("/api/agent/analyze-prescription", { image_base64: imageBase64 })
    .then((r) => r.data);
