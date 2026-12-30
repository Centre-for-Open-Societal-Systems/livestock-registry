/** Translate the package's validation action inside dateEntry's single dispatch wrapper. */
export function translateDateErrorAction(action: unknown, translateAction: (action: unknown) => unknown): unknown {
  return translateAction(action) as { type?: unknown; payload?: { widgetId?: unknown; errors?: unknown } };
}


