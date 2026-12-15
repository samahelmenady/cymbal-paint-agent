import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { messages as copy, type Locale } from "../i18n/translations";
import { api } from "../services/api";
import type {
  AgentEvent,
  BudgetResult,
  CatalogInfo,
  ChatMessage,
  ComparisonResult,
  Estimate,
  Product,
  Room,
  WhatIfResult,
} from "../types/paint";

const initialMessage: ChatMessage = { role: "assistant", content: copy.en.welcome };

export type StudioScreen = "discover" | "plan";

export function usePaintStudio() {
  const [activeScreen, setActiveScreen] = useState<StudioScreen>("discover");
  const [locale, setLocale] = useState<Locale>("en");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [mode, setMode] = useState("offline");
  const [modelName, setModelName] = useState<string | null>(null);
  const [agentReady, setAgentReady] = useState(true);
  const [agentReason, setAgentReason] = useState<string | null>(null);
  const [catalogInfo, setCatalogInfo] = useState<CatalogInfo | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([initialMessage]);
  const [products, setProducts] = useState<Product[]>([]);
  const [catalogMap, setCatalogMap] = useState<Record<string, Product>>({});
  const [searchQuery, setSearchQuery] = useState("");
  const [selected, setSelected] = useState<Product | null>(null);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [comparison, setComparison] = useState<ComparisonResult | null>(null);
  const [budgetResult, setBudgetResult] = useState<BudgetResult | null>(null);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [estimate, setEstimate] = useState<Estimate | null>(null);
  const [preview, setPreview] = useState<WhatIfResult | null>(null);
  const [progress, setProgress] = useState<AgentEvent[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const t = useCallback((key: string) => copy[locale][key as keyof typeof copy.en] ?? key, [locale]);
  const localeRef = useRef(locale);
  useEffect(() => {
    localeRef.current = locale;
  }, [locale]);
  const direction: "ltr" | "rtl" = locale === "ar" ? "rtl" : "ltr";

  const rememberProducts = useCallback((items: Product[]) => {
    setCatalogMap((previous) => {
      const next = { ...previous };
      for (const item of items) next[item.product_id] = item;
      return next;
    });
  }, []);

  useEffect(() => {
    let disposed = false;
    api.createSession().then(async (created) => {
      if (disposed) return;
      setSessionId(created.session_id);
      setMode(created.mode);
      setModelName(created.model ?? null);
      setAgentReady(created.agent_ready ?? true);
      setAgentReason(created.reason ?? null);
      if (created.catalog) setCatalogInfo(created.catalog);
      const [catalog, state] = await Promise.all([
        api.searchProducts(""),
        api.getState(created.session_id),
      ]);
      if (disposed) return;
      setProducts(catalog.products);
      rememberProducts(catalog.products);
      if (catalog.catalog) setCatalogInfo(catalog.catalog);
      setRooms(state.rooms);
      setSelected(state.selected_product);
      if (state.estimate !== undefined) setEstimate(state.estimate);
    }).catch(() => {
      if (!disposed) setError(copy[localeRef.current].error);
    });
    return () => {
      disposed = true;
    };
  }, [rememberProducts]);

  const loadEstimate = useCallback(async (id: string) => {
    try {
      setEstimate(await api.estimate(id));
    } catch {
      setEstimate(null);
    }
  }, []);

  async function searchCatalog(query: string) {
    setBusy(true);
    setError(null);
    setSearchQuery(query);
    try {
      const result = await api.searchProducts(query);
      setProducts(result.products);
      rememberProducts(result.products);
      if (result.catalog) setCatalogInfo(result.catalog);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t("error"));
    } finally {
      setBusy(false);
    }
  }

  async function sendMessage(value: string) {
    if (!sessionId) return;
    setBusy(true);
    setError(null);
    setProgress([]);
    setMessages((previous) => [...previous, { role: "user", content: value }]);
    try {
      const result = await api.chat(sessionId, value);
      setMessages((previous) => [...previous, { role: "assistant", content: result.text }]);
      setProgress(result.events);
      if (result.data.products) {
        setProducts(result.data.products);
        rememberProducts(result.data.products);
      }
      if (result.data.selected_product !== undefined) setSelected(result.data.selected_product);
      if (result.data.rooms !== undefined) setRooms(result.data.rooms);
      if (result.data.estimate !== undefined) setEstimate(result.data.estimate);
    } catch (caught) {
      const detail = caught instanceof Error ? caught.message : t("error");
      setError(detail);
      setMessages((previous) => [...previous, { role: "assistant", content: detail }]);
    } finally {
      setBusy(false);
    }
  }

  async function selectProduct(product: Product) {
    if (!sessionId) return;
    setBusy(true);
    setError(null);
    setPreview(null);
    try {
      const result = await api.selectProduct(sessionId, product);
      setSelected(result.selected_product);
      if (result.estimate !== undefined) setEstimate(result.estimate);
      else await loadEstimate(sessionId);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t("error"));
    } finally {
      setBusy(false);
    }
  }

  function toggleCompare(product: Product) {
    rememberProducts([product]);
    setCompareIds((previous) =>
      previous.includes(product.product_id)
        ? previous.filter((id) => id !== product.product_id)
        : [...previous, product.product_id],
    );
  }

  async function runComparison(payload: { product_ids: string[]; wall_area_m2?: number; coats?: number }) {
    if (!sessionId) return;
    setBusy(true);
    setError(null);
    try {
      setComparison(await api.compareProducts(sessionId, payload));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t("error"));
    } finally {
      setBusy(false);
    }
  }

  async function runBudget(payload: { budget: number; wall_area_m2?: number; coats?: number }) {
    if (!sessionId) return;
    setBusy(true);
    setError(null);
    try {
      setBudgetResult(await api.optimizeBudget(sessionId, payload));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t("error"));
    } finally {
      setBusy(false);
    }
  }

  async function addRoom(room: {
    name: string;
    length: number;
    width: number;
    height: number;
    windows: number;
    doors: number;
    coats: number;
  }): Promise<boolean> {
    if (!sessionId) return false;
    setBusy(true);
    setError(null);
    setPreview(null);
    try {
      const result = await api.addRoom(sessionId, room);
      setRooms(result.rooms);
      if (result.estimate !== undefined) setEstimate(result.estimate);
      else await loadEstimate(sessionId);
      return true;
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t("error"));
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function removeRoom(roomName: string) {
    if (!sessionId) return;
    setBusy(true);
    setError(null);
    setPreview(null);
    try {
      const result = await api.removeRoom(sessionId, roomName);
      setRooms(result.rooms);
      if (result.estimate !== undefined) setEstimate(result.estimate);
      else await loadEstimate(sessionId);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t("error"));
    } finally {
      setBusy(false);
    }
  }

  async function previewCoats(roomName: string, coats: number) {
    if (!sessionId) return;
    setBusy(true);
    setError(null);
    try {
      setPreview(await api.whatIfCoats(sessionId, { room_name: roomName, coats }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : t("error"));
    } finally {
      setBusy(false);
    }
  }

  const colors = useMemo(
    () => Array.from(new Set(products.flatMap((product) => product.colors))).slice(0, 8),
    [products],
  );
  const compareProducts = useMemo(
    () => compareIds.map((id) => catalogMap[id]).filter((item): item is Product => Boolean(item)),
    [compareIds, catalogMap],
  );
  const reportUrl = sessionId && estimate ? api.reportUrl(sessionId) : null;
  const modePillLabel =
    mode === "gemini_api"
      ? `${t("geminiMode")}${modelName ? ` · ${modelName}` : ""}`
      : mode === "local_adk"
        ? `${t("vertexMode")}${modelName ? ` · ${modelName}` : ""}`
        : mode === "agent_engine"
          ? t("engineMode")
          : t("offline");

  return {
    activeScreen,
    setActiveScreen,
    locale,
    setLocale,
    direction,
    t,
    mode,
    modePillLabel,
    agentReady,
    agentReason,
    catalogInfo,
    messages,
    products,
    searchQuery,
    setSearchQuery,
    searchCatalog,
    selected,
    selectProduct,
    compareIds,
    compareProducts,
    toggleCompare,
    removeCompare: (productId: string) =>
      setCompareIds((previous) => previous.filter((id) => id !== productId)),
    comparison,
    runComparison,
    budgetResult,
    runBudget,
    rooms,
    addRoom,
    removeRoom,
    estimate,
    preview,
    previewCoats,
    progress,
    busy,
    error,
    colors,
    reportUrl,
    sendMessage,
  };
}
