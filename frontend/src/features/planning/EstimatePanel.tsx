import { ArrowDownToLine, Ruler } from "lucide-react";
import type { Estimate, Product } from "../../types/paint";

type Props = {
  selected: Product | null;
  estimate: Estimate | null;
  roomCount: number;
  reportUrl: string | null;
  error: string | null;
  onBackToDiscover: () => void;
  t: (key: string) => string;
};

export function EstimatePanel({
  selected,
  estimate,
  roomCount,
  reportUrl,
  error,
  onBackToDiscover,
  t,
}: Props) {
  return (
    <section className="panel estimate-panel" aria-label={t("estimate")}>
      <div className="panel__header panel__header--tight">
        <div>
          <span className="section-kicker">COST SUMMARY</span>
          <h2>{t("estimate")}</h2>
        </div>
        <Ruler size={20} className="muted-icon" />
      </div>

      {error && <p className="inline-error inline-error--banner" role="alert">{error}</p>}

      <div className="estimate-details">
        <div className="detail-row">
          <span>{t("selectedPaint")}</span>
          <strong>{selected ? selected.name : t("noPaintSelected")}</strong>
        </div>
        <div className="detail-row">
          <span>{t("roomsSaved")}</span>
          <strong>{roomCount}</strong>
        </div>
        {selected?.coverage_rate != null && (
          <div className="detail-row">
            <span>{t("coverage")}</span>
            <strong>{selected.coverage_rate} m²/L</strong>
          </div>
        )}
        {selected?.container_litres != null && (
          <div className="detail-row">
            <span>{t("container")}</span>
            <strong>{selected.container_litres} L</strong>
          </div>
        )}
      </div>

      {!estimate ? (
        <div className="estimate-empty">
          <p>{t("emptyRooms")}</p>
          {!selected && (
            <button type="button" className="button button--secondary" onClick={onBackToDiscover}>
              {t("backToDiscover")}
            </button>
          )}
        </div>
      ) : (
        <div className="estimate-metrics">
          <div className="metric-grid">
            <div className="metric-tile">
              <span>{t("quantity")}</span>
              <strong>{estimate.litres.toFixed(1)} L</strong>
            </div>
            <div className="metric-tile">
              <span>{t("containers")}</span>
              <strong>{estimate.container_count}</strong>
            </div>
          </div>

          <div className="estimate-total-card">
            <span>{t("total")}</span>
            <strong>
              {estimate.total_cost.toFixed(2)} <small>{estimate.currency}</small>
            </strong>
          </div>

          <p className="estimate-meta">{estimate.purchasing}</p>
          {estimate.source_id && (
            <p className="estimate-meta">
              {t("sources")}: {estimate.source_id}
            </p>
          )}
        </div>
      )}

      <div className="estimate-footer">
        {reportUrl ? (
          <a className="button button--primary button--full report-button" href={reportUrl}>
            <ArrowDownToLine size={17} />
            <span>{t("report")}</span>
          </a>
        ) : (
          <button type="button" className="button button--primary button--full report-button" disabled>
            <ArrowDownToLine size={17} />
            <span>{t("report")}</span>
          </button>
        )}
        <p className="estimate-disclaimer">{t("disclaimer")}</p>
      </div>
    </section>
  );
}
