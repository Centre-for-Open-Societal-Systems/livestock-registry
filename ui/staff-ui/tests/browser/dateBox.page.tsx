// The page dateBox.mjs types in: the platform's intake form, row window and edit window around one date each.
import { useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { NextIntlClientProvider } from 'next-intl';
import { SectionRenderer, SectionsContainer, createWidgetStore } from '@openg2p/registry-widgets';
import { RegistryWidgetProvider } from '@/shared/widgets/RegistryWidgetProvider';
import vaccinationFixture from '../fixtures/livestock_vaccination_details_section_01.json';

const query = new URLSearchParams(location.search);
const stored = query.get('stored') || null;
const place = query.get('place');
const dueTest = place === 'due';
const ROOT = 'date-box';
// place=new: a new row, whose required date suggests today.
const isNew = place === 'new';
// place=calving: a new row, whose second date is suggested from the first one and the name.
const isCalving = place === 'calving';
const rowWindow = isNew || isCalving || dueTest || place === 'row' || place === 'old';
const date = {
    widget: 'date', 'widget-type': 'input', 'widget-label': 'Date', 'widget-required': isNew,
    ...(isNew || place === 'old' ? { widget: 'oan-suggested-date', 'widget-data-default': 'today' } : {}),
    'widget-data-format': { calendar: 'gregory', dateFormat: 'DD/MM/YYYY', inputMethod: 'picker', dateConstraint: 'past-only' },
    'widget-data-options': { minDate: '1900-01-01', maxDate: 'today' },
};
const name = { widget: 'text', 'widget-type': 'input', 'widget-label': 'Name' };
const due = {
    widget: 'oan-next-due-date', 'widget-type': 'input', 'widget-label': 'Due', 'column-key': 'due', 'widget-data-path': 'due',
    'widget-data-format': { calendar: 'gregory', dateFormat: 'DD/MM/YYYY', inputMethod: 'picker' },
    'widget-date-offset': { baseField: 'born', optionsField: 'name', days: { CATTLE: 283, GOATS: 150 }, changeable: true },
};
const section = dueTest ? vaccinationFixture.section : {
    'section-id': 'date_box', 'section-title': 'Dates', 'section-editable': true,
    panels: [{ panels: [{ widgets: rowWindow
        ? [{ widget: 'dialog-table', 'widget-type': 'dialog-table', 'widget-id': 'rows', 'widget-label': 'Rows', 'widget-data-path': `${ROOT}.rows`,
            'widget-data-operations': { add: true, edit: true, remove: true },
            'widget-data-columns': [{ ...name, 'column-key': 'name', 'widget-data-path': 'name' }, { ...date, 'column-key': 'born', 'widget-data-path': 'born' }, ...(isCalving ? [due] : [])] }]
        : [{ ...name, 'widget-id': 'name', 'widget-data-path': `${ROOT}.name` }, { ...date, 'widget-id': 'born', 'widget-data-path': `${ROOT}.born` }] }] }],
};
const other = { ...section, 'section-id': 'other', 'section-title': 'Other', panels: [{ panels: [{ widgets: [{ ...name, 'widget-id': 'other', 'widget-data-path': `${ROOT}.other` }] }] }] };

function Page() {
    const store = useMemo(() => createWidgetStore(), []);
    const sectionId = dueTest ? vaccinationFixture.sectionRegisterId : ROOT;
    const vaccineOptions = [
        { value_id: 'VACCINE_A', value_display: 'Vaccine A', interval_days: 30, species: 'CATTLE' },
        { value_id: 'VACCINE_B', value_display: 'Vaccine B', interval_days: 90, species: 'CATTLE' },
        { value_id: 'VACCINE_NONE', value_display: 'Vaccine without interval', species: 'CATTLE' },
    ];
    const initial = dueTest ? { [sectionId]: { records: stored ? [{ internal_record_id: '1', vaccination_date: stored, vaccine_type: 'VACCINE_A', species: 'CATTLE', next_due_date: '1985-11-04' }] : [] } } : { [ROOT]: rowWindow ? { rows: isNew || isCalving ? [] : [{ internal_record_id: '1', name: 'A', born: stored }] } : { name: 'A', born: stored } };
    const [data] = useState(initial);
    const saves: unknown[] = ((window as any).saves ??= []);
    (window as any).store = store;
    const onSectionSave = async (change: unknown) => { saves.push(change); };
    return (
        <RegistryWidgetProvider store={store as never} schemaData={data as never} hostContext={{ attributes: { VACCINE_TYPE: vaccineOptions } } as never}>
            {place === 'edit'
                ? <SectionRenderer section={section as never} mode="RegistryView" isDraft isAccessible sectionRegisterId={sectionId} schemaData={data as never} onSectionSave={onSectionSave as never} />
                : <SectionsContainer sections={[section, other] as never} mode="IntakeForm" isDraft onSectionSave={onSectionSave as never} />}
        </RegistryWidgetProvider>
    );
}

createRoot(document.getElementById('root')!).render(
    <NextIntlClientProvider locale="en" messages={{ validation_date_full: 'Enter the full date', common: { dateMustBeInPast: 'Date must be in the past' } }} onError={() => {}} getMessageFallback={({ key }) => key}>
        <div style={{ padding: 24 }}><Page /></div>
    </NextIntlClientProvider>,
);
