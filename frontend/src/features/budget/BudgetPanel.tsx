import { Wallet } from "lucide-react";
import { useState } from "react";
import type { BudgetResult } from "../../types/paint";

type Props = {
  hasRooms: boolean;
  busy: boolean;
  result: BudgetResult | null;
  onCheckBudget: (payload: { budget: number; wall_area_m2?: number; coats?: number }) => Promise<void>;
  t: (key: string) => string;
};

export function BudgetPanel({ hasRooms, busy, result, onCheckBudget, t }: Props) {
  const [budget, setBudget] = useState("");
  const [wallArea, setWallArea] = useState("");
  const [coats, setCoats] = useState("2");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!budget.trim() || busy) return;
    const payload: { budget: number; wall_area_m2?: number; coats?: number } = {
      budget: Number(budget),
    };
    if (wallArea.trim()) {
      payload.wall_area_m2 = Number(wallArea.trim());
      payload.coats = Number(coats) || 2;
    }
    await onCheckBudget(payload);
  }

  return (
    <section className="panel tool-panel" aria-label={t("budget")}>
      <div className="panel__header panel__header--tight">
        <div>
          <span className="section-kicker">BUDGET OPTIMIZATION</span>
          <h2>{t("budget")}</h2>
        </div>
        <Wallet size={18} className="muted-icon" />
      </div>

      <form className="tool-form" onSubmit={submit}>
        <div className="inline-form-row">
          <label>
            {t("budgetPlaceholder")}
            <input
              type="number"
              min="0"
              step="0.01"
              required
              value={budget}
              onChange={(event) => setBudget(event.target.value)}
              placeholder="100"
            />
          </label>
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
            {t("budgetAction")}
          </button>
        </div>
      </form>

      {result && (
        <div className="results-scroll">
          {result.feasible ? (
            <>
              <p className="results-meta">
                {t("budgetFeasible")} ({result.budget.toFixed(2)} {result.currency})
              </p>
              <ul className="comparison-list">
                {result.choices.map((item) => (
                  <li key={item.product_id}>
                    <div>
                      <strong>{item.name}</strong>
                      <small>{item.container_count} container(s) · {item.litres.toFixed(2)} L</small>
                    </div>
                    <strong className="tabular-price">
                      {item.total_cost.toFixed(2)} {item.currency}
                    </strong>
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <p className="inline-error">
              {t("budgetInfeasible")}{" "}
              {result.all_options[0] && (
                <span>
                  {t("cheapestOption")}: {result.all_options[0].name} ({result.all_options[0].total_cost.toFixed(2)} {result.currency})
                </span>
              )}
            </p>
          )}
        </div>
      )}
    </section>
  );
}
