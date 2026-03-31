/**
 * src/api/tasks.js — Task Library (Template) API calls.
 */
import client from "./client";

export const getTaskTemplates = () =>
  client.get("/api/tasks/").then((r) => r.data);

export const createTaskTemplate = (data) =>
  client.post("/api/tasks/", data).then((r) => r.data);

export const deleteTaskTemplate = (id) =>
  client.delete(`/api/tasks/${id}`).then((r) => r.data);

export const uploadTaskVideo = (templateId, file) => {
  const formData = new FormData();
  formData.append("file", file);
  return client
    .post(`/api/tasks/${templateId}/upload-video`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    })
    .then((r) => r.data);
};
