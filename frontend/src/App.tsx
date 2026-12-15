import { Header } from "./components/Header";
import { BudgetPanel } from "./features/budget/BudgetPanel";
import { CatalogSection } from "./features/catalog/CatalogSection";
import { ChatPanel } from "./features/chat/ChatPanel";
import { ComparisonPanel } from "./features/comparison/ComparisonPanel";
import { EstimatePanel } from "./features/planning/EstimatePanel";
import { RoomPlanner } from "./features/planning/RoomPlanner";
import { usePaintStudio } from "./hooks/usePaintStudio";

export default function App() {
  const studio = usePaintStudio();

  return (
    <div className="app-shell" dir={studio.direction}>
      <Header
        activeScreen={studio.activeScreen}
        onSelectScreen={studio.setActiveScreen}
        roomCount={studio.rooms.length}
        compareCount={studio.compareIds.length}
        locale={studio.locale}
        mode={studio.mode}
        modePillLabel={studio.modePillLabel}
        agentReady={studio.agentReady}
        onToggleLocale={() => studio.setLocale(studio.locale === "en" ? "ar" : "en")}
        t={studio.t}
      />

      <main id="home" className="studio-viewport">
        {studio.activeScreen === "discover" ? (
          <div className="screen-discover" role="tabpanel" aria-label={studio.t("navDiscover")}>
            <CatalogSection
              products={studio.products}
              selected={studio.selected}
              compareIds={studio.compareIds}
              colors={studio.colors}
              searchQuery={studio.searchQuery}
              busy={studio.busy}
              error={studio.error}
              onSearchQueryChange={studio.setSearchQuery}
              onSearch={studio.searchCatalog}
              onSelect={studio.selectProduct}
              onToggleCompare={studio.toggleCompare}
              onContinueToPlan={() => studio.setActiveScreen("plan")}
              t={studio.t}
            />
            <ChatPanel
              messages={studio.messages}
              onSend={studio.sendMessage}
              busy={studio.busy}
              agentReady={studio.agentReady}
              statusNote={studio.agentReason}
              progress={studio.progress}
              t={studio.t}
            />
          </div>
        ) : (
          <div className="screen-plan" role="tabpanel" aria-label={studio.t("navPlan")}>
            <RoomPlanner
              selected={studio.selected}
              rooms={studio.rooms}
              busy={studio.busy}
              canPreview={Boolean(studio.selected && studio.rooms.length > 0)}
              preview={studio.preview}
              onAdd={studio.addRoom}
              onRemove={studio.removeRoom}
              onPreview={studio.previewCoats}
              onBackToDiscover={() => studio.setActiveScreen("discover")}
              t={studio.t}
            />
            <div className="plan-middle-stack">
              <ComparisonPanel
                compareProducts={studio.compareProducts}
                hasRooms={studio.rooms.length > 0}
                busy={studio.busy}
                result={studio.comparison}
                onCompare={studio.runComparison}
                onRemoveCompare={studio.removeCompare}
                onBackToDiscover={() => studio.setActiveScreen("discover")}
                t={studio.t}
              />
              <BudgetPanel
                hasRooms={studio.rooms.length > 0}
                busy={studio.busy}
                result={studio.budgetResult}
                onCheckBudget={studio.runBudget}
                t={studio.t}
              />
            </div>
            <EstimatePanel
              selected={studio.selected}
              estimate={studio.estimate}
              roomCount={studio.rooms.length}
              reportUrl={studio.reportUrl}
              error={studio.error}
              onBackToDiscover={() => studio.setActiveScreen("discover")}
              t={studio.t}
            />
          </div>
        )}
      </main>
    </div>
  );
}
