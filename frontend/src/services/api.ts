import type {
  BudgetResult,
  CatalogInfo,
  ChatMessage,
  ChatResponse,
  ComparisonResult,
  Estimate,
  HealthResponse,
  Product,
  Room,
  WhatIfResult,
} from "../types/paint";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers =
    init?.body !== undefined
      ? { "Content-Type": "application/json", ...init?.headers }
      : { ...init?.headers };
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthResponse>("/api/health"),
  createSession: () =>
    request<{
      session_id: string;
      mode: string;
      label: string;
      model?: string | null;
      agent_ready?: boolean;
      catalog?: CatalogInfo;
      reason?: string | null;
    }>("/api/sessions", { method: "POST" }),
  deleteSession: (id: string) =>
    request<{ deleted: boolean }>(`/api/sessions/${id}`, { method: "DELETE" }),
  getState: (id: string) =>
    request<{
      selected_product: Product | null;
      rooms: Room[];
      estimate?: Estimate | null;
      messages?: ChatMessage[];
      mode?: string;
      catalog?: CatalogInfo;
    }>(`/api/sessions/${id}/state`),
  searchProducts: (query: string) =>
    request<{
      status: string;
      products: Product[];
      message?: string;
      synthetic: boolean;
      catalog?: CatalogInfo;
    }>(`/api/products?q=${encodeURIComponent(query)}`),
  selectProduct: (id: string, product: Product) =>
    request<{
      selected_product: Product;
      estimate?: Estimate | null;
      synthetic: boolean;
      catalog?: CatalogInfo;
    }>(`/api/sessions/${id}/products/select`, {
      method: "POST",
      body: JSON.stringify({ product_id: product.product_id, product }),
    }),
  compareProducts: (
    id: string,
    payload: { product_ids: string[]; wall_area_m2?: number; coats?: number },
  ) =>
    request<ComparisonResult>(`/api/sessions/${id}/compare`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  optimizeBudget: (
    id: string,
    payload: { budget: number; product_ids?: string[]; wall_area_m2?: number; coats?: number },
  ) =>
    request<BudgetResult>(`/api/sessions/${id}/budget`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  addRoom: (
    id: string,
    room: Omit<Room, "area"> & {
      length: number;
      width: number;
      height: number;
      windows: number;
      doors: number;
    },
  ) =>
    request<{ room: Room; rooms: Room[]; estimate?: Estimate | null }>(
      `/api/sessions/${id}/rooms`,
      { method: "POST", body: JSON.stringify(room) },
    ),
  removeRoom: (id: string, roomName: string) =>
    request<{ deleted: string; rooms: Room[]; estimate?: Estimate | null }>(
      `/api/sessions/${id}/rooms/${encodeURIComponent(roomName)}`,
      { method: "DELETE" },
    ),
  whatIfCoats: (id: string, payload: { room_name: string; coats: number }) =>
    request<WhatIfResult>(`/api/sessions/${id}/rooms/what-if`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  estimate: (id: string) => request<Estimate>(`/api/sessions/${id}/estimate`),
  chat: (id: string, message: string) =>
    request<ChatResponse>(`/api/sessions/${id}/chat`, {
      method: "POST",
      body: JSON.stringify({ message }),
    }),
  reportUrl: (id: string) => `${API_URL}/api/sessions/${id}/report.pdf`,
};
