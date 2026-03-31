/**
 * src/api/compliance.js — Compliance API calls to FastAPI backend.
 */
import client from "./client";

export const getCompliance = (patientId) =>
  client.get(`/api/patients/${patientId}/compliance`).then((r) => r.data);

export const getComplianceCalendar = (patientId, startDate, endDate) =>
  client
    .get(`/api/patients/${patientId}/compliance/calendar`, {
      params: { start_date: startDate, end_date: endDate },
    })
    .then((r) => r.data);

export const getVideoUrl = (recordId) =>
  client.get(`/api/compliance/${recordId}/video-url`).then((r) => r.data);

export const overrideCompliance = (recordId, status) =>
  client.put(`/api/compliance/${recordId}/override`, { status }).then((r) => r.data);

export const addDoctorNotes = (recordId, notes) =>
  client.put(`/api/compliance/${recordId}/notes`, { doctor_notes: notes }).then((r) => r.data);
