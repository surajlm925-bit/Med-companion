/**
 * src/api/patients.js — Patient API calls to FastAPI backend.
 */
import client from "./client";

export const getPatients = () => client.get("/api/patients").then((r) => r.data);

export const getPatient = (id) => client.get(`/api/patients/${id}`).then((r) => r.data);

export const createPatient = (data) =>
  client.post("/api/patients", data).then((r) => r.data);

export const updatePatient = (id, data) =>
  client.put(`/api/patients/${id}`, data).then((r) => r.data);

export const deletePatient = (id) =>
  client.delete(`/api/patients/${id}`).then((r) => r.data);

export const getPatientRemindersToday = (id) =>
  client.get(`/api/patients/${id}/reminders/today`).then((r) => r.data);
