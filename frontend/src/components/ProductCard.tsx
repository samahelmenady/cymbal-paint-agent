import { Check, GitCompareArrows, Plus } from "lucide-react";
import sampleGlossImg from "../assets/product-images/sample-gloss-product.jpg";
import sampleMatteImg from "../assets/product-images/sample-matte-product.jpg";
import type { Product } from "../types/paint";

const LOCAL_PRODUCT_IMAGES: Record<string, string> = {
  "synthetic-sample-matte": sampleMatteImg,
  "synthetic-sample-gloss": sampleGlossImg,
};

const NAMED_SWATCHES: Record<string, string> = {
  white: "#f3f2ed",
  "warm grey": "#cdc6ba",
  "warm gray": "#cdc6ba",
  blue: "#88a6b8",
  green: "#8ea38b",
  sage: "#8b9b89",
  beige: "#e1d7c3",
  sand: "#d8c8aa",
  cream: "#f2ebd9",
  grey: "#b5b8b4",
  gray: "#b5b8b4",
  black: "#313532",
};

export function resolveSwatch(color: string): string | undefined {
  const trimmed = color.trim();
  if (trimmed.startsWith("#")) return trimmed;
  return NAMED_SWATCHES[trimmed.toLowerCase()];
}

type Props = {
  product: Product;
  selected: boolean;
  comparing: boolean;
  onSelect: (product: Product) => void;
  onToggleCompare: (product: Product) => void;
  selectLabel: string;
  selectedLabel: string;
  compareLabel: string;
  comparingLabel: string;
};

export function ProductCard({
  product,
  selected,
  comparing,
  onSelect,
  onToggleCompare,
  selectLabel,
  selectedLabel,
  compareLabel,
  comparingLabel,
}: Props) {
  const primary = product.colors[0] ?? "#d8d5ca";
  const secondary = product.colors[1];
  const primaryBg = resolveSwatch(primary);
  const secondaryBg = secondary ? resolveSwatch(secondary) : undefined;
  const swatchBg =
    primaryBg && secondaryBg
      ? `linear-gradient(135deg, ${primaryBg} 0%, ${primaryBg} 38%, ${secondaryBg} 100%)`
      : primaryBg;
  const imageSrc = product.image_uri ?? LOCAL_PRODUCT_IMAGES[product.product_id] ?? null;
  return (
    <article className={`product-card ${selected ? "product-card--selected" : ""}`}>
      <div
        className="product-card__swatch"
        style={imageSrc ? undefined : { background: swatchBg }}
        aria-label={`Color swatch: ${primary}`}
      >
        {imageSrc ? (
          <img
            src={imageSrc}
            alt={product.name}
            className="product-card__image"
            loading="eager"
          />
        ) : (
          !primaryBg && <span>{primary.slice(0, 1).toUpperCase()}</span>
        )}
        <span className="product-card__finish">{product.synthetic ? "DEMO" : "FINISH"}</span>
      </div>
      <div className="product-card__body">
        <div className="product-card__top">
          <span className="product-card__colors">
            {product.colors.slice(0, 2).join(" · ") || "Cymbal collection"}
          </span>
          <span className="product-card__price">
            {product.price != null ? `${product.price.toFixed(2)} ${product.currency}` : "N/A"}
          </span>
        </div>
        <h3>{product.name}</h3>
        <p className="product-card__spec">
          {product.coverage_rate ? `${product.coverage_rate} m²/L` : "Coverage unknown"}
          {product.container_litres ? ` · ${product.container_litres} L container` : ""}
        </p>
        <div className="product-card__swatches">
          {product.colors.slice(0, 4).map((shade) => (
            <span key={shade} className="mini-swatch" title={shade}>
              <i style={{ background: resolveSwatch(shade) ?? "#d8d5ca" }} />
              {shade}
            </span>
          ))}
        </div>
        <div className="product-card__footer">
          <a
            className="source-link"
            href={product.source_uri || "#source"}
            onClick={product.source_uri ? undefined : (event) => event.preventDefault()}
            title={product.source_id}
          >
            {product.synthetic ? `Synthetic · ${product.source_id}` : product.source_id}
          </a>
          <div className="product-card__actions">
            <button
              type="button"
              className={`chip-action ${comparing ? "chip-action--active" : ""}`}
              onClick={() => onToggleCompare(product)}
              aria-pressed={comparing}
              aria-label={`${compareLabel} ${product.name}`}
            >
              <GitCompareArrows size={14} />
              <span>{comparing ? comparingLabel : compareLabel}</span>
            </button>
            <button
              type="button"
              className={`chip-action chip-action--primary ${selected ? "chip-action--selected" : ""}`}
              onClick={() => onSelect(product)}
              aria-pressed={selected}
              aria-label={`Select ${product.name}`}
            >
              {selected ? <Check size={14} /> : <Plus size={14} />}
              <span>{selected ? selectedLabel : selectLabel}</span>
            </button>
          </div>
        </div>
      </div>
    </article>
  );
}
