import { ArrowLeft, Plus, Trash2, X } from "lucide-react";
import { useState } from "react";
import type { Product, Room, WhatIfResult } from "../../types/paint";

type Props = {
  selected: Product | null;
  rooms: Room[];
  busy: boolean;
  canPreview: boolean;
  preview: WhatIfResult | null;
  onAdd: (room: {
    name: string;
    length: number;
    width: number;
    height: number;
    windows: number;
    doors: number;
    coats: number;
  }) => Promise<boolean>;
  onRemove: (roomName: string) => Promise<void>;
  onPreview: (roomName: string, coats: number) => Promise<void>;
  onBackToDiscover: () => void;
  t: (key: string) => string;
};

export function RoomPlanner({
  selected,
  rooms,
  busy,
  canPreview,
  preview,
  onAdd,
  onRemove,
  onPreview,
  onBackToDiscover,
  t,
}: Props) {
  const [open, setOpen] = useState(rooms.length === 0);
  const [name, setName] = useState("");
  const [length, setLength] = useState("4");
  const [width, setWidth] = useState("3");
  const [height, setHeight] = useState("2.5");
  const [windows, setWindows] = useState("1");
  const [doors, setDoors] = useState("1");
  const [coats, setCoats] = useState("2");
  const [previewCoats, setPreviewCoats] = useState("3");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    const ok = await onAdd({
      name: name.trim(),
      length: Number(length),
      width: Number(width),
      height: Number(height),
      windows: Number(windows),
      doors: Number(doors),
      coats: Number(coats),
    });
    if (ok) {
      setName("");
      setOpen(false);
    }
  }

  return (
    <section className="panel planner-panel" aria-label={t("rooms")}>
      <div className="panel__header panel__header--tight">
        <div>
          <span className="section-kicker">{t("planEyebrow")}</span>
          <h2>{t("rooms")}</h2>
        </div>
        <button
          type="button"
          className={`button button--compact ${open ? "button--ghost" : "button--secondary"}`}
          onClick={() => setOpen(!open)}
          aria-expanded={open}
        >
          {open ? <X size={15} /> : <Plus size={15} />}
          <span>{open ? t("closeForm") : t("addRoom")}</span>
        </button>
      </div>

      <div className="selected-strip">
        <div>
          <span className="selected-strip__label">{t("selectedPaint")}</span>
          <strong>{selected ? selected.name : t("noPaintSelected")}</strong>
        </div>
        <button type="button" className="link-button" onClick={onBackToDiscover}>
          <ArrowLeft size={14} />
          <span>{t("backToDiscover")}</span>
        </button>
      </div>

      <div className="planner-scroll">
        {rooms.length > 0 && (
          <ul className="room-list">
            {rooms.map((room) => (
              <li key={room.name}>
                <span className="room-dot" />
                <div className="room-item__body">
                  <strong>{room.name}</strong>
                  <small>
                    {room.area.toFixed(1)} m² · {room.coats} {t("coats").toLowerCase()}
                  </small>
                </div>
                <button
                  type="button"
                  className="room-remove"
                  disabled={busy}
                  onClick={() => void onRemove(room.name)}
                  aria-label={`${t("removeRoom")} ${room.name}`}
                  title={t("removeRoom")}
                >
                  <Trash2 size={16} />
                </button>
              </li>
            ))}
          </ul>
        )}

        {open && (
          <form className="room-form" onSubmit={submit}>
            <label>
              {t("roomName")}
              <input
                required
                value={name}
                onChange={(event) => setName(event.target.value)}
                maxLength={80}
                placeholder="Living Room"
              />
            </label>
            <div className="room-form__grid">
              <label>{t("length")}<input required type="number" min="0.1" step="0.1" value={length} onChange={(event) => setLength(event.target.value)} /></label>
              <label>{t("width")}<input required type="number" min="0.1" step="0.1" value={width} onChange={(event) => setWidth(event.target.value)} /></label>
              <label>{t("height")}<input required type="number" min="0.1" step="0.1" value={height} onChange={(event) => setHeight(event.target.value)} /></label>
              <label>{t("windows")}<input required type="number" min="0" step="1" value={windows} onChange={(event) => setWindows(event.target.value)} /></label>
              <label>{t("doors")}<input required type="number" min="0" step="1" value={doors} onChange={(event) => setDoors(event.target.value)} /></label>
              <label>{t("coats")}<input required type="number" min="1" step="1" value={coats} onChange={(event) => setCoats(event.target.value)} /></label>
            </div>
            <button className="button button--primary button--full" disabled={busy}>
              {t("saveRoom")}
            </button>
          </form>
        )}

        {rooms.length === 0 && !open && <p className="empty-state">{t("emptyRooms")}</p>}
      </div>

      {rooms.length > 0 && canPreview && (
        <div className="what-if-box">
          <div className="what-if-row">
            <label className="what-if-label" htmlFor="what-if-coats">
              {t("whatIf")} ({rooms[0].name})
            </label>
            <input
              id="what-if-coats"
              type="number"
              min="1"
              max="20"
              step="1"
              value={previewCoats}
              onChange={(event) => setPreviewCoats(event.target.value)}
            />
            <button
              type="button"
              className="button button--secondary button--compact"
              disabled={busy}
              onClick={() => void onPreview(rooms[0].name, Number(previewCoats) || 2)}
            >
              {t("whatIf")}
            </button>
          </div>
          {preview && (
            <p className="preview-note">
              {preview.preview_room} ({preview.preview_coats} coats):{" "}
              <strong>{preview.litres.toFixed(1)} L</strong> ·{" "}
              <strong>{preview.total_cost.toFixed(2)} {preview.currency}</strong> — {t("previewResult")}
            </p>
          )}
        </div>
      )}
    </section>
  );
}
