import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const mockApi = vi.hoisted(() => ({
  health: vi.fn(),
  createSession: vi.fn(),
  getState: vi.fn(),
  searchProducts: vi.fn(),
  chat: vi.fn(),
  selectProduct: vi.fn(),
  compareProducts: vi.fn(),
  optimizeBudget: vi.fn(),
  addRoom: vi.fn(),
  removeRoom: vi.fn(),
  whatIfCoats: vi.fn(),
  estimate: vi.fn(),
  reportUrl: vi.fn(() => "http://api/report.pdf"),
}));
vi.mock("./services/api", () => ({ api: mockApi }));

const product = {
  product_id: "matte",
  name: "Sample Matte (Synthetic)",
  coverage_rate: 10,
  container_litres: 2.5,
  price: 20,
  currency: "TEST",
  source_id: "fixture:matte",
  colors: ["#ded8c8", "white"],
  synthetic: true,
};

const secondProduct = {
  product_id: "gloss",
  name: "Sample Gloss (Synthetic)",
  coverage_rate: 8,
  container_litres: 2.5,
  price: 24,
  currency: "TEST",
  source_id: "fixture:gloss",
  colors: ["white", "blue"],
  synthetic: true,
};

describe("Paint Studio two-screen application", () => {
  afterEach(() => {
    cleanup();
  });

  beforeEach(() => {
    vi.clearAllMocks();
    mockApi.createSession.mockResolvedValue({
      session_id: "session-1",
      mode: "offline",
      label: "Synthetic offline demo",
      agent_ready: true,
      catalog: {
        catalog_type: "synthetic_training_fixture",
        synthetic: true,
        source_label: "Synthetic local fixture (not live inventory)",
      },
    });
    mockApi.getState.mockResolvedValue({ selected_product: null, rooms: [], estimate: null });
    mockApi.searchProducts.mockResolvedValue({
      status: "ok",
      products: [product, secondProduct],
      synthetic: true,
    });
  });

  it("renders Screen 1 with synthetic demo label, catalog, and assistant", async () => {
    render(<App />);
    expect(await screen.findByText("Sample Matte (Synthetic)")).toBeInTheDocument();
    expect(screen.getByText(/Synthetic sample products/)).toBeInTheDocument();
    expect(screen.getByText(/Tell me what you’re hoping to change/)).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Discover & Assistant" })).toHaveAttribute("aria-selected", "true");
  });

  it("sends chat on Screen 1 and preserves synced state on Screen 2", async () => {
    mockApi.chat.mockResolvedValue({
      text: "Here are the sourced options.",
      data: {
        products: [product],
        selected_product: product,
        rooms: [{ name: "Studio", area: 30, coats: 2 }],
        estimate: {
          rooms: [{ name: "Studio", area: 30, coats: 2 }],
          litres: 6,
          container_count: 3,
          total_cost: 60,
          currency: "TEST",
          source_id: "fixture:matte",
          purchasing: "pooled same product, 2.5 L containers",
        },
      },
      events: [
        { type: "agent", label: "search_agent" },
        { type: "tool", label: "search_catalog" },
        { type: "complete", label: "Response ready" },
      ],
      mode: "gemini_api",
    });
    render(<App />);
    const input = await screen.findByLabelText("Ask about color, paint, or your rooms…");
    fireEvent.change(input, { target: { value: "Show me paint" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect(await screen.findByText("Here are the sourced options.")).toBeInTheDocument();
    expect(mockApi.chat).toHaveBeenCalledWith("session-1", "Show me paint");
    expect(screen.queryByLabelText("Observed agent events")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /Plan & Estimate/ }));
    expect(await screen.findByText("Studio")).toBeInTheDocument();
    expect(screen.getByText(/60\.00/)).toBeInTheDocument();
    expect(mockApi.createSession).toHaveBeenCalledTimes(1);
  });

  it("switches to Arabic across both screens without recreating the session", async () => {
    render(<App />);
    await screen.findByText("Sample Matte (Synthetic)");
    fireEvent.click(screen.getByRole("button", { name: "Switch language" }));
    expect(screen.getByText("استوديو سيمبال للدهانات")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: /التخطيط والتقدير/ }));
    expect(screen.getByText("غرفك")).toBeInTheDocument();
    expect(mockApi.createSession).toHaveBeenCalledTimes(1);
  });

  it("keeps recoverable API failure visible", async () => {
    mockApi.searchProducts.mockRejectedValue(new Error("offline"));
    render(<App />);
    expect((await screen.findAllByText("Something went wrong. Please try again.")).length).toBeGreaterThan(0);
  });

  it("supports comparison and budget optimization on Screen 2", async () => {
    mockApi.compareProducts.mockResolvedValue({
      status: "ok",
      basis: "custom_area",
      wall_area_m2: 30,
      coats: 2,
      products: [
        {
          product_id: "matte",
          name: "Sample Matte (Synthetic)",
          coverage_rate: 10,
          container_litres: 2.5,
          price: 20,
          currency: "TEST",
          source_id: "fixture:matte",
          litres: 6,
          container_count: 3,
          total_cost: 60,
          synthetic: true,
        },
      ],
      catalog: { catalog_type: "synthetic_training_fixture", synthetic: true, source_label: "fixture" },
    });
    mockApi.optimizeBudget.mockResolvedValue({
      status: "ok",
      feasible: true,
      budget: 70,
      currency: "TEST",
      basis: "custom_area",
      wall_area_m2: 30,
      coats: 2,
      choices: [
        {
          product_id: "matte",
          name: "Sample Matte (Synthetic)",
          coverage_rate: 10,
          container_litres: 2.5,
          price: 20,
          currency: "TEST",
          source_id: "fixture:matte",
          litres: 6,
          container_count: 3,
          total_cost: 60,
          synthetic: true,
        },
      ],
      all_options: [],
      catalog: { catalog_type: "synthetic_training_fixture", synthetic: true, source_label: "fixture" },
    });
    render(<App />);
    await screen.findByText("Sample Matte (Synthetic)");
    fireEvent.click(screen.getByRole("button", { name: "Compare Sample Matte (Synthetic)" }));
    fireEvent.click(screen.getByRole("tab", { name: /Plan & Estimate/ }));

    const areaInputs = screen.getAllByLabelText("Wall area (m²)");
    fireEvent.change(areaInputs[0], { target: { value: "30" } });
    fireEvent.click(screen.getByRole("button", { name: "Compare" }));
    expect(await screen.findByText("60.00 TEST")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Max budget"), { target: { value: "70" } });
    fireEvent.change(areaInputs[1], { target: { value: "30" } });
    fireEvent.click(screen.getByRole("button", { name: "Check" }));
    expect(await screen.findByText(/Options within budget/)).toBeInTheDocument();
  });

  it("displays unconfigured Gemini API warning honestly", async () => {
    mockApi.createSession.mockResolvedValue({
      session_id: "session-gemini",
      mode: "gemini_api",
      label: "Gemini API · Multi-agent AI",
      model: "gemini-2.5-flash",
      agent_ready: false,
      reason: "GOOGLE_API_KEY is required for gemini_api mode.",
      catalog: {
        catalog_type: "synthetic_training_fixture",
        synthetic: true,
        source_label: "Synthetic local fixture (not live inventory)",
      },
    });
    render(<App />);
    expect(await screen.findByText("GOOGLE_API_KEY is required for gemini_api mode.")).toBeInTheDocument();
    expect(screen.getByText(/Gemini API/)).toBeInTheDocument();
  });

  it("renders markdown bold and bullet lists safely in assistant messages", async () => {
    mockApi.chat.mockResolvedValue({
      text: "Available:\n\n- **Sample Matte** — 20 TEST\n- *Sample Gloss* — `24 TEST`",
      data: {},
      events: [{ type: "complete", label: "Response ready" }],
      mode: "gemini_api",
    });
    render(<App />);
    const input = await screen.findByLabelText("Ask about color, paint, or your rooms…");
    fireEvent.change(input, { target: { value: "List paints" } });
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    const bold = await screen.findByText("Sample Matte");
    expect(bold.tagName).toBe("STRONG");
    expect(screen.getByText("Sample Gloss").tagName).toBe("EM");
    expect(screen.getByText("24 TEST").tagName).toBe("CODE");
    expect(screen.queryByText(/\*\*Sample Matte\*\*/)).not.toBeInTheDocument();
  });
});
