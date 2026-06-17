const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

function getToken() {
  return localStorage.getItem("immotrend_token");
}

async function apiFetch(path, options = {}) {
  const token = getToken();
  const headers = { "Content-Type": "application/json", ...options.headers };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(err.detail || "Erreur serveur", res.status);
  }
  return res.json();
}

// Auth
export async function register(pseudo, email, password) {
  const data = await apiFetch("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify({ pseudo, email, password }),
  });
  localStorage.setItem("immotrend_token", data.access_token);
  localStorage.setItem("immotrend_user", JSON.stringify(data.user));
  return data;
}

export async function login(email, password) {
  const data = await apiFetch("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  localStorage.setItem("immotrend_token", data.access_token);
  localStorage.setItem("immotrend_user", JSON.stringify(data.user));
  return data;
}

export function logout() {
  localStorage.removeItem("immotrend_token");
  localStorage.removeItem("immotrend_user");
}

export function getCurrentUser() {
  try {
    return JSON.parse(localStorage.getItem("immotrend_user"));
  } catch {
    return null;
  }
}

export function isAuthenticated() {
  return !!getToken();
}

// Marché
export async function getPrediction(city, includeProjects = true) {
  return apiFetch("/api/v1/predict", {
    method: "POST",
    body: JSON.stringify({ city, include_projects: includeProjects }),
  });
}

export async function getPriceHistory(city) {
  return apiFetch(`/api/v1/history/${encodeURIComponent(city)}`);
}

export async function getUrbanProjects(city) {
  return apiFetch(`/api/v1/projects/${encodeURIComponent(city)}`);
}

export async function getCities() {
  return apiFetch("/api/v1/cities");
}

// Favoris
export async function getFavoris() {
  return apiFetch("/api/v1/auth/favoris");
}

export async function addFavori(ville) {
  return apiFetch(`/api/v1/auth/favoris/${encodeURIComponent(ville)}`, { method: "POST" });
}

export async function removeFavori(ville) {
  return apiFetch(`/api/v1/auth/favoris/${encodeURIComponent(ville)}`, { method: "DELETE" });
}
