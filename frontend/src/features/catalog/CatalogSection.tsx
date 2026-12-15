import { ArrowRight, Search } from "lucide-react";
import { ProductCard, resolveSwatch } from "../../components/ProductCard";
import type { Product } from "../../types/paint";

type Props = {
  products: Product[];
  selected: Product | null;
  compareIds: string[];
  colors: string[];
  searchQuery: string;
  busy: boolean;
  error: string | null;
  onSearchQueryChange: (value: string) => void;
  onSearch: (query: string) => Promise<void>;
  onSelect: (product: Product) => Promise<void>;
  onToggleCompare: (product: Product) => void;
  onContinueToPlan: () => void;
  t: (key: string) => string;
};

export function CatalogSection({
  products,
  selected,
  compareIds,
  colors,
  searchQuery,
  busy,
  error,
  onSearchQueryChange,
  onSearch,
  onSelect,
  onToggleCompare,
  onContinueToPlan,
  t,
}: Props) {
  return (
    <section className="panel catalog-panel" aria-label={t("products")}>
      <div className="panel__header">
        <div>
          <span className="section-kicker">{t("eyebrow")}</span>
          <h1>{t("products")}</h1>
        </div>
        <div className="catalog-meta">
          <span className="result-count">{products.length} items</span>
        </div>
      </div>

      <form
        className="catalog-search"
        onSubmit={(event) => {
          event.preventDefault();
          void onSearch(searchQuery);
        }}
      >
        <Search size={16} className="muted-icon" />
        <input
          aria-label={t("searchPlaceholder")}
          placeholder={t("searchPlaceholder")}
          value={searchQuery}
          onChange={(event) => onSearchQueryChange(event.target.value)}
        />
        <button type="submit" className="button button--primary button--compact" disabled={busy}>
          {t("searchAction")}
        </button>
        {searchQuery && (
          <button
            type="button"
            className="button button--ghost button--compact"
            disabled={busy}
            onClick={() => void onSearch("")}
          >
            {t("clearSearch")}
          </button>
        )}
      </form>

      {error && <p className="inline-error inline-error--banner" role="alert">{error}</p>}

      <div className="catalog-scroll">
        {products.length === 0 ? (
          <div className="empty-state">
            {error ? t("error") : "No matching products yet. Try another keyword or color swatch."}
          </div>
        ) : (
          <div className="product-grid">
            {products.map((product) => (
              <ProductCard
                key={product.product_id}
                product={product}
                selected={selected?.product_id === product.product_id}
                comparing={compareIds.includes(product.product_id)}
                onSelect={(item) => void onSelect(item)}
                onToggleCompare={onToggleCompare}
                selectLabel={t("select")}
                selectedLabel={t("selected")}
                compareLabel={t("compare")}
                comparingLabel={t("comparing")}
              />
            ))}
          </div>
        )}
      </div>

      <div className="catalog-footer">
        <div className="palette-bar">
          <div className="palette-bar__label">
            <strong>{t("paletteTitle")}</strong>
            <span>{t("paletteHint")}</span>
          </div>
          <div className="palette-swatches">
            {colors.map((color) => (
              <button
                key={color}
                type="button"
                className={`palette-pill ${searchQuery.toLowerCase() === color.toLowerCase() ? "palette-pill--active" : ""}`}
                onClick={() => void onSearch(color)}
                aria-label={`Color ${color}`}
                title={color}
              >
                <span className="palette-dot" style={{ background: resolveSwatch(color) ?? "#d8d5ca" }} />
                <span>{color}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="selection-cta">
          <div className="selection-cta__info">
            <span className="selection-cta__kicker">{t("selectedPaint")}</span>
            <strong>{selected ? selected.name : t("noPaintSelected")}</strong>
          </div>
          <button
            type="button"
            className="button button--primary"
            onClick={onContinueToPlan}
          >
            <span>{t("continueToPlan")}</span>
            <ArrowRight size={16} />
          </button>
        </div>
      </div>
    </section>
  );
}
