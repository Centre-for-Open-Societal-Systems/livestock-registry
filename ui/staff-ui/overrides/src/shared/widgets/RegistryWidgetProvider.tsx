'use client';

import { useCallback, useEffect, useMemo, useRef, type ComponentProps } from 'react';
import { WidgetProvider, createWidgetStore } from '@openg2p/registry-widgets';
import { useTranslations } from 'next-intl';
import { useRuntimeConfig } from '@/context/RuntimeConfigContext';
import { dataSourceRequestHandler } from '@/shared/services';
import { brandingToWidgetTheme } from '@/shared/widgets/brandingToWidgetTheme';
// OAN: registers the OAN widgets once, after the package's defaults, wherever
// registry widgets render.
import '@/oan/widgets/register';
// OAN: validation messages show their translated text, not their key.
import { nextIntlLookup, translateValidationAction, translatingStore } from '@/oan/validationMessages';
import { installDateEntry } from '@/oan/widgets/dateEntry';

type RegistryWidgetProviderProps = ComponentProps<typeof WidgetProvider>;

export function RegistryWidgetProvider({
  t,
  theme,
  store,
  dataSourceRequestHandler: handler,
  ...props
}: RegistryWidgetProviderProps) {
  const translations = useTranslations();
  const { config } = useRuntimeConfig();
  const brandingTheme = useMemo(
    () => brandingToWidgetTheme(config.branding),
    [config.branding],
  );

  // OAN: the same store (WidgetProvider makes one when none is given), with a
  // dispatch that translates "validation_*" message keys. The lookup is read
  // through a ref so a new translator never replaces the store.
  const lookup = useRef(nextIntlLookup(translations));
  lookup.current = nextIntlLookup(translations);
  const widgetStore = useMemo(
    () => translatingStore(store ?? createWidgetStore(), (key) => lookup.current(key)),
    [store],
  );
  const rootRef = useRef<HTMLDivElement>(null);
  const translateDateAction = useCallback((action: unknown) =>
    translateValidationAction(action, (key) => lookup.current(key)), []);
  const dateMessage = lookup.current('validation_date_full') ?? 'Enter the full date';
  installDateEntry(widgetStore, { message: dateMessage, translateAction: translateDateAction });
  useEffect(() => {
    if (rootRef.current) installDateEntry(widgetStore, { message: dateMessage, translateAction: translateDateAction }, rootRef.current);
  }, [widgetStore, dateMessage, translateDateAction]);

  return (
    <WidgetProvider
      {...props}
      store={widgetStore}
      t={t ?? translations}
      theme={theme ?? brandingTheme}
      dataSourceRequestHandler={handler ?? dataSourceRequestHandler}
    >
      <div ref={rootRef} style={{ display: 'contents' }}>{props.children}</div>
    </WidgetProvider>
  );
}
