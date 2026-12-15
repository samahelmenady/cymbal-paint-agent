export type CatalogInfo = {
  catalog_type: string;
  catalog_version?: string;
  catalog_name?: string;
  synthetic: boolean;
  product_count?: number;
  source_label: string;
};

export type Product = {
  product_id: string;
  name: string;
  coverage_rate: number | null;
  container_litres: number | null;
  price: number | null;
  currency: string | null;
  source_id: string;
  source_uri?: string | null;
  source_title?: string | null;
  image_uri?: string | null;
  colors: string[];
  synthetic: boolean;
};

export type Room = { name: string; area: number; coats: number };

export type Estimate = {
  rooms: Room[];
  litres: number;
  container_count: number;
  total_cost: number;
  currency: string;
  source_id: string;
  purchasing: string;
};

export type WhatIfResult = Estimate & {
  preview_room: string;
  preview_coats: number;
};

export type ComparisonItem = {
  product_id: string;
  name: string;
  coverage_rate: number;
  container_litres: number;
  price: number;
  currency: string;
  source_id: string;
  litres: number;
  container_count: number;
  total_cost: number;
  synthetic: boolean;
};

export type ComparisonResult = {
  status: string;
  products: ComparisonItem[];
  basis: "custom_area" | "session_rooms";
  wall_area_m2: number;
  coats: number;
  catalog: CatalogInfo;
};

export type BudgetResult = {
  status: string;
  feasible: boolean;
  budget: number;
  currency: string;
  choices: ComparisonItem[];
  all_options: ComparisonItem[];
  basis: "custom_area" | "session_rooms";
  wall_area_m2: number;
  coats: number;
  catalog: CatalogInfo;
};

export type HealthResponse = {
  status: string;
  mode: string;
  mode_label: string;
  model: string | null;
  agent_ready: boolean;
  key_configured: boolean;
  catalog: CatalogInfo;
  reason: string | null;
};

export type ChatMessage = { role: "user" | "assistant"; content: string };
export type AgentEvent = { type: string; label: string };

export type ChatResponse = {
  session_id: string;
  text: string;
  data: {
    products?: Product[];
    selected_product?: Product | null;
    rooms?: Room[];
    estimate?: Estimate | null;
  };
  events: AgentEvent[];
  mode: string;
};
