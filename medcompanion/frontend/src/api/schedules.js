/**
 * src/api/schedules.js — Schedule API calls to FastAPI backend.
 */
import client from "./client";

export const getSchedules = (patientId) =>
  client.get(`/api/patients/${patientId}/schedules`).then((r) => r.data);

export const createSchedule = (patientId, data) =>
  client.post(`/api/patients/${patientId}/schedules`, data).then((r) => r.data);

export const deleteSchedule = (scheduleId) =>
  client.delete(`/api/schedules/${scheduleId}`).then((r) => r.data);
