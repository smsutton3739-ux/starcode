"use client";

import { useRef, type KeyboardEvent, type ReactNode } from "react";

/**
 * The six traditions as tabs, following the WAI-ARIA tabs pattern with automatic
 * activation: arrow keys, Home and End move between tabs and select as they go, and only
 * the selected tab is in the Tab order.
 *
 * Every panel is rendered, the unselected ones `hidden`, so the static HTML carries all
 * six traditions' text for a reader without JavaScript and for a crawler (decision D4).
 */
export function TraditionTabs({
  tabs,
  panels,
  selected,
  onSelect,
  idPrefix,
}: {
  tabs: Array<{ key: string; label: string }>;
  panels: ReactNode[];
  selected: number;
  onSelect: (index: number) => void;
  idPrefix: string;
}) {
  const refs = useRef<Array<HTMLButtonElement | null>>([]);

  const move = (to: number) => {
    const next = (to + tabs.length) % tabs.length;
    onSelect(next);
    refs.current[next]?.focus();
  };

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const keys: Record<string, () => void> = {
      ArrowRight: () => move(selected + 1),
      ArrowLeft: () => move(selected - 1),
      Home: () => move(0),
      End: () => move(tabs.length - 1),
    };
    const action = keys[event.key];
    if (action) {
      event.preventDefault();
      action();
    }
  };

  return (
    <div>
      <div role="tablist" aria-label="Traditions" className="flex flex-wrap gap-2">
        {tabs.map((tab, index) => {
          const active = index === selected;
          return (
            <button
              key={tab.key}
              ref={(element) => {
                refs.current[index] = element;
              }}
              type="button"
              role="tab"
              id={`${idPrefix}-tab-${tab.key}`}
              aria-selected={active}
              aria-controls={`${idPrefix}-panel-${tab.key}`}
              tabIndex={active ? 0 : -1}
              onClick={() => onSelect(index)}
              onKeyDown={onKeyDown}
              className={`min-h-11 rounded-full border px-4 font-mono text-[13px] transition-colors ${
                active
                  ? "border-gold-300 bg-gold-300 text-ink-950"
                  : "border-ink-300 text-ink-700 hover:bg-ink-100 dark:border-ink-600 dark:text-ink-200 dark:hover:bg-ink-800"
              }`}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {tabs.map((tab, index) => (
        <div
          key={tab.key}
          role="tabpanel"
          id={`${idPrefix}-panel-${tab.key}`}
          aria-labelledby={`${idPrefix}-tab-${tab.key}`}
          hidden={index !== selected}
          tabIndex={0}
          className="mt-4"
        >
          {panels[index]}
        </div>
      ))}
    </div>
  );
}
