import { createElement } from 'react';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Provider } from 'react-redux';
import { afterEach, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, waitFor } from '@testing-library/react';
import { SectionRenderer, WidgetProvider, createWidgetStore, setValue, setValues, widgetRegistry } from '@openg2p/registry-widgets';
import '../overrides/src/oan/widgets/register';
import { AgeWidget } from '../overrides/src/oan/widgets/AgeWidget';
import { installDateEntry } from '../overrides/src/oan/widgets/dateEntry';
import { DATE_BOX, leave, leaveUnfinished, shownDate, typeDate } from './dateBoxes';
import type { WidgetStore } from '@openg2p/registry-widgets';

vi.mock('../overrides/src/oan/widgets/AnimalPickerWidget', () => ({ AnimalPickerWidget: () => null }));
vi.mock('@/i18n/navigation', () => ({ Link: ({ children }: { children: string }) => children }));

type SeededSection = { section: Record<string, any>; sectionId: string; sectionRegisterId: string };
const FIXTURES = resolve(dirname(fileURLToPath(import.meta.url)), 'fixtures');
function seeded(name: string): SeededSection {
  return JSON.parse(readFileSync(resolve(FIXTURES, `${name}.json`), 'utf8')) as SeededSection;
}
const ANIMAL = seeded('livestock_animal_details_section_01');
const BREEDING = seeded('livestock_breeding_details_section_01');
const VACCINATION = seeded('livestock_vaccination_details_section_01');
const FARMER_RECORDS = seeded('livestock_farmer_livestock_records_section_01');
const allWidgets = (value: unknown): Array<Record<string, any>> => {
  if (Array.isArray(value)) return value.flatMap(allWidgets);
  if (!value || typeof value !== 'object') return [];
  const node = value as Record<string, any>;
  return (node.widget ? [node] : []).concat(Object.values(node).flatMap(allWidgets));
};
const formId = (seed: SeededSection) => String(seed.section['section-id'] ?? seed.sectionId);
function renderSection(seed: SeededSection, dataSourceRequestHandler: (...args: any[]) => Promise<unknown>) {
  const store = createWidgetStore();
  const initial = { [seed.sectionRegisterId]: { records: [] } };
  const saveCalls: unknown[] = [];
  store.dispatch(setValues(initial as never));
  const view = render(createElement(Provider as never, { store },
    createElement(WidgetProvider as never, { store, dataSourceRequestHandler },
      createElement(SectionRenderer as never, {
        section: seed.section,
        sectionRegisterId: seed.sectionRegisterId,
        dbSectionId: seed.sectionId,
        schemaData: initial,
        dataSourceRequestHandler,
        onSectionSave: (change: unknown) => saveCalls.push(change),
      }))));
  return { store, saveCalls, view };
}
async function openRowDialog(seed: SeededSection, view: ReturnType<typeof render>['container']) {
  const section = view.querySelector(`[data-section-id="${formId(seed)}"]`);
  const open = section?.querySelector('button');
  if (!open) throw new Error(`No section opener for ${seed.sectionId}`);
  fireEvent.click(open);
  await waitFor(() => expect(view.querySelector(`[data-section-id="${formId(seed)}"]`)).not.toBeNull());
  const edit = view.querySelector(`[data-section-id="${formId(seed)}"]`) as HTMLElement;
  const add = Array.from(edit.querySelectorAll('button')).find((button) => /add new record/i.test(button.textContent ?? ''));
  if (!add) throw new Error(`No row-window button for ${seed.sectionId}`);
  fireEvent.click(add);
  await waitFor(() => expect(document.querySelector('.dialog-table-modal')).not.toBeNull());
  return document.querySelector('.dialog-table-modal') as HTMLElement;
}
function handler() {
  return async (_service: string, _endpoint: string, _method: string, params: Record<string, unknown>) => {
    if (params.list_code === 'VACCINE_TYPE') return [{ value_id: 'VACCINE_A', value_code: 'VACCINE_A', attributes: { interval_days: 365 } }];
    return [];
  };
}
afterEach(cleanup);

it('makes every seeded date Gregorian and keeps each twin display-only beside its source', () => {
  for (const seed of [ANIMAL, BREEDING, VACCINATION]) {
    const widgets = allWidgets(seed.section);
    for (const date of widgets.filter((widget) => ['date', 'oan-next-due-date', 'oan-suggested-date'].includes(widget.widget) && widget['widget-readonly'] !== true)) {
      const twin = widgets.find((widget) => widget.widget === 'oan-ethiopian-twin' && widget['column-key'] === `${date['column-key']}_ec`);
      expect(date['widget-data-format']?.calendar).toBe('gregory');
      expect(twin).toBeDefined();
      expect(twin?.['widget-gregorian-field']).toBe(date['column-key']);
      expect(twin?.['widget-label']).toBe(`${date['widget-label']} (Ethiopian calendar)`);
      expect(twin?.['widget-readonly']).toBe(true);
      expect(twin?.['widget-required']).toBe(false);
      expect(twin?.['widget-twin-save']).toBe(false);
      expect(twin?.['widget-data-path']).toBeUndefined();
      expect(twin?.['column-visible-in-table']).toBe(false);
    }
  }
});

it('shows birth twin and live age in the actual animal row edit window and keeps the Ethiopian text out of the form values', async () => {
  const rendered = renderSection(ANIMAL, handler());
  const dialog = await openRowDialog(ANIMAL, rendered.view.container);
  const speciesRules = dialog.querySelector('[data-widget-id$="-species_rules"]')?.closest<HTMLElement>('[data-widget-id]')?.dataset.widgetId;
  if (speciesRules) rendered.store.dispatch(setValue({ widgetId: speciesRules, value: 'is_flock_species=false requires_ear_tag=true' } as never));
  await waitFor(() => expect(dialog.querySelector(`[data-widget-id$="-date_of_birth"] ${DATE_BOX}`)).not.toBeNull());
  const date = dialog.querySelector(`[data-widget-id$="-date_of_birth"] ${DATE_BOX}`) as HTMLInputElement;
  expect(date).toBeDefined();
  typeDate(date, '2023-09-12');
  await waitFor(() => expect(dialog.textContent).toContain('2016-01-01'));
  expect(rendered.store.getState().widget.values[date.closest<HTMLElement>('[data-widget-id]')!.dataset.widgetId!]).toBe('2023-09-12');
  expect(rendered.store.getState().widget.values[date.closest<HTMLElement>('[data-widget-id]')!.dataset.widgetId!.replace('date_of_birth', 'date_of_birth_ec')]).toBeUndefined();
});

it('keeps the read-only age live as its Gregorian birth date changes', async () => {
  const store = createWidgetStore();
  const dateId = 'ls_animal_details_table-dlg-1-date_of_birth';
  const ageId = 'ls_animal_details_table-dlg-1-age';
  store.dispatch(setValues({ [dateId]: '2023-09-12' } as never));
  const view = render(createElement(Provider as never, { store },
    createElement(WidgetProvider as never, { store },
      createElement(AgeWidget as never, { config: {
        widget: 'oan-age', 'widget-id': ageId, 'column-key': 'age',
        'widget-age-from-date': { baseField: 'date_of_birth' },
      } }))));
  await waitFor(() => expect(view.container.textContent).toContain('years'));
  const before = view.container.textContent;
  store.dispatch(setValue({ widgetId: dateId, value: '2024-09-12' } as never));
  await waitFor(() => expect(view.container.textContent).not.toBe(before));
});

it('shows a vaccination twin and follows the next-due suggestion in the actual row edit window', async () => {
  const rendered = renderSection(VACCINATION, handler());
  const dialog = await openRowDialog(VACCINATION, rendered.view.container);
  const vaccineType = dialog.querySelector('[data-widget-id$="-vaccine_type"]')?.closest<HTMLElement>('[data-widget-id]')?.dataset.widgetId;
  if (vaccineType) rendered.store.dispatch(setValue({ widgetId: vaccineType, value: 'VACCINE_A' } as never));
  const date = dialog.querySelector(`[data-widget-id$="-vaccination_date"] ${DATE_BOX}`) as HTMLInputElement;
  expect(date).toBeDefined();
  typeDate(date, '2023-09-12');
  await waitFor(() => expect(dialog.textContent).toContain('2016-01-01'));
  await waitFor(() => expect(shownDate(dialog.querySelector(`[data-widget-id$="-next_due_date"] ${DATE_BOX}`) as HTMLInputElement)).toBe('2024-09-11'));
  expect(rendered.store.getState().widget.values[date.closest<HTMLElement>('[data-widget-id]')!.dataset.widgetId!]).toBe('2023-09-12');
});

it('puts the Gregorian date and no Ethiopian date into the saved vaccination row', async () => {
  const { store, view } = renderSection(VACCINATION, handler());
  const dialog = await openRowDialog(VACCINATION, view.container);
  const date = dialog.querySelector(`[data-widget-id$="-vaccination_date"] ${DATE_BOX}`) as HTMLInputElement;
  const prefix = date.closest<HTMLElement>('[data-widget-id]')!.dataset.widgetId!.replace(/vaccination_date$/, '');
  act(() => { store.dispatch(setValues({
    [`${prefix}ear_tag_id`]: 'ET0000000013', [`${prefix}vaccine_type`]: 'VACCINE_A', [`${prefix}batch_number`]: 'B1', [`${prefix}administered_by`]: 'Synthetic Person',
  } as never)); });
  typeDate(date, '2023-09-12');
  await waitFor(() => expect(dialog.textContent).toContain('2016-01-01'));
  fireEvent.click(Array.from(dialog.querySelectorAll('button')).find((button) => /^save$/i.test(button.textContent ?? ''))!);
  await waitFor(() => expect(document.querySelector('.dialog-table-modal')).toBeNull());
  const rows = JSON.stringify(store.getState().widget.values);
  expect(rows).toContain('"vaccination_date":"2023-09-12"');
  expect(rows).not.toContain('2016-01-01');
  // The package lists every column of the window in the row, so the display-only column is there, but empty.
  expect(rows).toContain('"vaccination_date_ec":null');
});

it('blocks the actual vaccination row Save button while a Gregorian date is unfinished', async () => {
  const rendered = renderSection(VACCINATION, handler());
  installDateEntry(rendered.store, { message: 'Enter the full date' }, rendered.view.container);
  const dialog = await openRowDialog(VACCINATION, rendered.view.container);
  const date = dialog.querySelector(`[data-widget-id$="-vaccination_date"] ${DATE_BOX}`) as HTMLInputElement;
  expect(date).toBeDefined();
  const dateId = date.closest<HTMLElement>('[data-widget-id]')!.dataset.widgetId!;
  typeDate(date, '2020-03-04');
  leave(date);
  const before = rendered.store.getState().widget.values[dateId];
  expect(before).toBe('2020-03-04');
  leaveUnfinished(date);
  await waitFor(() => expect(rendered.store.getState().widget.errors[dateId]).toContain('Enter the full date'));
  let saved = false;
  const save = Array.from(dialog.querySelectorAll('button')).find((button) => /^save$/i.test(button.textContent ?? ''))!;
  save.addEventListener('click', () => { saved = true; });
  fireEvent.click(save);
  expect(saved).toBe(false);
  expect(rendered.store.getState().widget.values[dateId]).toBe(before);
});

it('holds the vaccination row while its date is in the future, and saves it once the date is right', async () => {
  const { store, view } = renderSection(VACCINATION, handler());
  installDateEntry(store, { message: 'Enter the full date' }, view.container);
  const dialog = await openRowDialog(VACCINATION, view.container);
  const date = dialog.querySelector(`[data-widget-id$="-vaccination_date"] ${DATE_BOX}`) as HTMLInputElement;
  const prefix = date.closest<HTMLElement>('[data-widget-id]')!.dataset.widgetId!.replace(/vaccination_date$/, '');
  act(() => { store.dispatch(setValues({
    [`${prefix}ear_tag_id`]: 'ET0000000013', [`${prefix}vaccine_type`]: 'VACCINE_A', [`${prefix}batch_number`]: 'B1', [`${prefix}administered_by`]: 'Synthetic Person',
  } as never)); });
  const save = () => fireEvent.click(Array.from(dialog.querySelectorAll('button')).find((button) => /^save$/i.test(button.textContent ?? ''))!);
  typeDate(date, '2999-01-01');
  leave(date);
  save(); save();
  await waitFor(() => expect(dialog.textContent).toContain('Date must be in the past'));
  expect(document.querySelector('.dialog-table-modal')).not.toBeNull();
  typeDate(date, '2023-09-12');
  leave(date);
  save();
  await waitFor(() => expect(document.querySelector('.dialog-table-modal')).toBeNull());
  expect(JSON.stringify(store.getState().widget.values)).toContain('"vaccination_date":"2023-09-12"');
});

it.each([['registration_date', ANIMAL], ['vaccination_date', VACCINATION]] as const)('suggests today once for the seeded %s: cleared, it stays empty and holds the row', async (field, seed) => {
  const { store, view } = renderSection(seed, handler());
  installDateEntry(store, { message: 'Enter the full date' }, view.container);
  const dialog = await openRowDialog(seed, view.container);
  const date = dialog.querySelector(`[data-widget-id$="-${field}"] ${DATE_BOX}`) as HTMLInputElement;
  const dateId = date.closest<HTMLElement>('[data-widget-id]')!.dataset.widgetId!;
  const now = new Date();
  const today = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map((part) => String(part).padStart(2, '0')).join('-');
  await waitFor(() => expect(store.getState().widget.values[dateId]).toBe(today));
  expect(shownDate(date)).toBe(today);
  typeDate(date, '');
  leave(date);
  await act(async () => { await new Promise((done) => setTimeout(done, 50)); });
  expect(shownDate(date)).toBe('');
  expect(store.getState().widget.values[dateId] || '').toBe('');
  fireEvent.click(Array.from(dialog.querySelectorAll('button')).find((button) => /^save$/i.test(button.textContent ?? ''))!);
  await waitFor(() => expect(date.closest('.dialog-table-field')!.textContent).toMatch(/required/i));
  expect(document.querySelector('.dialog-table-modal')).not.toBeNull();
  expect(store.getState().widget.values[dateId] || '').toBe('');
});

it('shows a breeding twin and follows the calving suggestion in the actual row edit window', async () => {
  const rendered = renderSection(BREEDING, handler());
  const dialog = await openRowDialog(BREEDING, rendered.view.container);
  const eventType = dialog.querySelector('[data-widget-id$="-event_type"]')?.closest<HTMLElement>('[data-widget-id]')?.dataset.widgetId;
  const species = dialog.querySelector('[data-widget-id$="-species"]')?.closest<HTMLElement>('[data-widget-id]')?.dataset.widgetId;
  if (eventType) rendered.store.dispatch(setValue({ widgetId: eventType, value: 'NATURAL' } as never));
  if (species) rendered.store.dispatch(setValue({ widgetId: species, value: 'CATTLE' } as never));
  await waitFor(() => expect(dialog.querySelector(`[data-widget-id$="-breeding_date"] ${DATE_BOX}`)).not.toBeNull());
  const date = dialog.querySelector(`[data-widget-id$="-breeding_date"] ${DATE_BOX}`) as HTMLInputElement;
  expect(date).toBeDefined();
  typeDate(date, '2023-09-12');
  await waitFor(() => expect(dialog.textContent).toContain('2016-01-01'));
  await waitFor(() => expect(shownDate(dialog.querySelector(`[data-widget-id$="-expected_calving_date"] ${DATE_BOX}`) as HTMLInputElement)).toBe('2024-06-21'));
  expect(rendered.store.getState().widget.values[date.closest<HTMLElement>('[data-widget-id]')!.dataset.widgetId!]).toBe('2023-09-12');
});

it('keeps a calving date that somebody changed, but not a next due date, which the server derives', async () => {
  for (const [seed, field, option, base, first, kept] of [
    [BREEDING, 'expected_calving_date', ['species', 'GOATS'], 'breeding_date', '2024-02-09', '2024-03-01'],
    [VACCINATION, 'next_due_date', ['vaccine_type', 'VACCINE_A'], 'vaccination_date', '2024-09-11', '2024-09-11'],
  ] as const) {
    const { store, view } = renderSection(seed, handler());
    const dialog = await openRowDialog(seed, view.container);
    const box = (key: string) => dialog.querySelector(`[data-widget-id$="-${key}"] ${DATE_BOX}`) as HTMLInputElement;
    const prefix = dialog.querySelector<HTMLElement>('[data-widget-id$="-event_type"], [data-widget-id$="-vaccine_type"]')!.dataset.widgetId!.replace(/(event|vaccine)_type$/, '');
    act(() => { store.dispatch(setValues({ [`${prefix}event_type`]: 'NATURAL', [`${prefix}${option[0]}`]: option[1] } as never)); });
    await waitFor(() => expect(box(base)).not.toBeNull());
    typeDate(box(base), '2023-09-12');
    leave(box(base));
    await waitFor(() => expect(shownDate(box(field))).toBe(first));
    typeDate(box(field), '2024-03-01');
    leave(box(field));
    await act(async () => { await new Promise((done) => setTimeout(done, 50)); });
    expect(shownDate(box(field))).toBe(kept);
    cleanup();
  }
});

it('shows Gregorian registration dates and the empty-date dash in the real Farmer livestock table', async () => {
  const store = createWidgetStore();
  const records = [
    { registration_date: '2023-09-12', total_animals: 2, record_status: 'ACTIVE' },
    { registration_date: '2023-09-13', total_animals: 1, record_status: 'ACTIVE' },
    { registration_date: null, total_animals: 3, record_status: 'ACTIVE' },
  ];
  const initial = { [FARMER_RECORDS.sectionRegisterId]: { records } };
  store.dispatch(setValues(initial as never));
  const view = render(createElement(Provider as never, { store },
    createElement(WidgetProvider as never, { store, schemaData: initial, dataSourceRequestHandler: handler() },
      createElement(SectionRenderer as never, {
        section: FARMER_RECORDS.section,
        sectionRegisterId: FARMER_RECORDS.sectionRegisterId,
        dbSectionId: FARMER_RECORDS.sectionId,
        schemaData: initial,
        dataSourceRequestHandler: handler(),
      }))));
  await waitFor(() => expect(view.container.querySelectorAll('tbody tr')).toHaveLength(3));
  const rows = Array.from(view.container.querySelectorAll('tbody tr'));
  expect(rows[0].querySelectorAll('td').item(1)?.textContent?.trim()).toBe('12/09/2023');
  expect(rows[1].querySelectorAll('td').item(1)?.textContent?.trim()).toBe('13/09/2023');
  expect(rows[2].querySelectorAll('td').item(1)?.textContent?.trim()).toBe('-');
});
