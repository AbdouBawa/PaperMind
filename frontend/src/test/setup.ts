// Zusätzliche Prüfungen wie toBeInTheDocument() für alle Tests
import "@testing-library/jest-dom/vitest";

// jsdom kennt einige Browserfunktionen nicht, die Radix (Auswahlmenü, Popover) braucht
class ResizeObserverStub {
  observe() {}
  unobserve() {}
  disconnect() {}
}
globalThis.ResizeObserver ??= ResizeObserverStub;
Element.prototype.hasPointerCapture ??= () => false;
Element.prototype.setPointerCapture ??= () => {};
Element.prototype.releasePointerCapture ??= () => {};
Element.prototype.scrollIntoView ??= () => {};
// Wie ein breiter Bildschirm: Keine Bedingung trifft zu
window.matchMedia ??= (query) =>
  Object.assign(new EventTarget(), {
    matches: false,
    media: query,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
  });
