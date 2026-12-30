type ErrorStore = {
  dispatch: (action: unknown) => unknown;
  getState: () => { widget?: { errors?: Record<string, string[]> } };
};

const installed = new WeakSet<object>();

function sameMessages(stored: unknown, next: unknown): boolean {
  return Array.isArray(stored) && Array.isArray(next) && stored.length === next.length &&
    stored.every((message, index) => message === next[index]);
}

/** Ignore only a set-error action that repeats the translated messages already in this widget. */
export function installDateErrorGuard(store: ErrorStore, translateAction: (action: unknown) => unknown): void {
  if (installed.has(store)) return;
  const original = store.dispatch.bind(store);
  store.dispatch = (action: unknown) => {
    const translated = translateAction(action) as { type?: unknown; payload?: { widgetId?: unknown; errors?: unknown } };
    const id = translated?.payload?.widgetId;
    if (translated?.type === 'widget/setError' && typeof id === 'string' &&
        sameMessages(store.getState().widget?.errors?.[id], translated.payload?.errors)) return translated;
    return original(translated);
  };
  installed.add(store);
}


