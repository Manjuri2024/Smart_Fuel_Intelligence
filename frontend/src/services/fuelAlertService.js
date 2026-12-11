import client from "./client.js";

export async function listFuelAlerts() {
  const response = await client.get("/fuel-alerts");
  return response.data;
}

export async function createFuelAlert(payload) {
  const response = await client.post("/fuel-alerts", payload);
  return response.data;
}

export async function updateFuelAlert(id, payload) {
  const response = await client.put(`/fuel-alerts/${id}`, payload);
  return response.data;
}

export async function deleteFuelAlert(id) {
  const response = await client.delete(`/fuel-alerts/${id}`);
  return response.data;
}

export async function toggleFuelAlert(id) {
  const response = await client.patch(`/fuel-alerts/${id}/toggle`);
  return response.data;
}
