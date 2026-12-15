import { GitCompareArrows } from "lucide-react";
import { useState } from "react";
import type { ComparisonResult, Product } from "../../types/paint";

type Props = {
  compareProducts: Product[];
  hasRooms: boolean;
  busy: boolean;
  result: ComparisonResult | null;
  onCompare: (payload: { product_ids: string[]; wall_area_m2?: number; coats?: number }) => Promise<void>;
  onRemoveCompare: (productId: string) => void;
  onBackToDiscover: () => void;
  t: (key: string) => string;
};

export function ComparisonPanel({
  compareProducts,
  hasRooms,
  busy,
  result,
  onCompare,
  onRemoveCompare,
  onBackToDiscover,
  t,
}: Props) {
  const [wallArea, setWallArea] = useState("");
  const [coats, setCoats] = useState("2");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (compareProducts.length === 0 || busy) return;
    const trimmed = wallArea.trim();
    const payload: { product_ids: string[]; wall_area_m2?: number; coats?: number } = {
      product_ids: compareProducts.map((item) => item.product_id),
    };
    if (trimmed) {
      payload.wall_area_m2 = Number(trimmed);
      payload.coats = Number(coats) || 2;
    }
    await onCompare(payload);
  }

  return (
    <section className="panel tool-panel" aria-label={t("compareTitle")}>
      <div className="panel__header panel__header--tight">
        <div>
          <span className="section-kicker">COST COMPARISON</span>
          <h2>{t("compareTitle")}</h2>
        </div>
        <GitCompareArrows size={18} className="muted-icon" />
      </div>

      {compareProducts.length === 0 ? (
        <div className="tool-empty">
          <p>{t("compareEmpty")}</p>
          <button type="button" className="button button--secondary button--compact" onClick={onBackToDiscover}>
            {t("backToDiscover")}
          </button>
        </div>
      ) : (
        <form className="tool-form" onSubmit={submit}>
          <div className="chip-row">
            {compareProducts.map((product) => (
              <button
                key={product.product_id}
                type="button"
                className="chip"
                onClick={() => onRemoveCompare(product.product_id)}
                title={`Remove ${product.name}`}
              >
                {product.name} ×
              </button>
            ))}
          </div>
          <div className="inline-form-row">
            <label>
              {t("wallArea")}
              <input
                type="number"
                min="0.1"
                step="0.1"
                value={wallArea}
                onChange={(event) => setWallArea(event.target.value)}
                placeholder={hasRooms ? t("useRoomsArea") : "30"}
                required={!hasRooms}
              />
            </label>
            <label className="field-narrow">
              {t("coats")}
              <input
                type="number"
                min="1"
                max="20"
                step="1"
                value={coats}
                onChange={(event) => setCoats(event.target.value)}
                disabled={!wallArea.trim() && hasRooms}
              />
            </label>
            <button type="submit" className="button button--primary button--compact" disabled={busy}>
              {t("compareAction")}
            </button>
          </div>
        </form>
      )}

      {result && (
        <div className="results-scroll">
          <p className="results-meta">
            {result.wall_area_m2.toFixed(1)} m² · {result.coats} coat(s) ({result.basis === "session_rooms" ? "saved rooms" : "custom"})
          </p>
          <ul className="comparison-list">
            {result.products.map((item) => (
              <li key={item.product_id}>
                <div>
                  <strong>{item.name}</strong>
                  <small>{item.litres.toFixed(2)} L · {item.container_count} container(s)</small>
                </div>
                <strong className="tabular-price">
                  {item.total_cost.toFixed(2)} {item.currency}
                </strong>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
