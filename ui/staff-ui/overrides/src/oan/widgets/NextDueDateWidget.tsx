'use client';

import { useEffect, useRef, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { DateInputWidget, setValue, useBaseWidget, useWidgetContext, type WidgetRootState } from '@openg2p/registry-widgets';
import { dialogSiblingId } from './dialog';
import { listValues, matches, type ListValue } from './listValues';

type Config = Record<string, any>;

/*
 * A date suggested from another date of the same row window: Next Due Date is the vaccination date plus the interval of
 * the vaccine, Expected Calving Date the breeding date plus the gestation period of the species.
 *
 * The next due date is derived: the server writes the same date on save and overwrites what was submitted
 * (G2PRegisterDomainServiceVaccination._populate_next_due_date), so the box always shows it. Only for a vaccine without
 * an interval is a typed date left alone. An approved Vaccine Schedule row, which the server prefers over the Master
 * Data interval, is not read here.
 *
 * With "changeable" the date is a suggestion, as the expected calving date: it follows the two fields until somebody
 * changes or clears it by hand, and then stays as it is. In a stored row, a date that differs from the suggestion, or is
 * empty, counts as changed by hand.
 *
 * Metadata (on the suggested column):
 *   "widget": "oan-next-due-date",
 *   "widget-date-offset": { "baseField": "vaccination_date", "optionsField": "vaccine_type",
 *                           "daysKey": "interval_days", "listCode": "VACCINE_TYPE" }
 * The days are the attribute "daysKey" of the chosen value in that Master Data list, or stand in the settings:
 *   "widget-date-offset": { "baseField": "breeding_date", "optionsField": "species", "days": { "CATTLE": 283 },
 *                           "changeable": true }
 */

const parse = (text: unknown): { date: Date; iso: boolean } | null => {
    const value = String(text ?? '').trim();
    let m = value.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (m) return { date: new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])), iso: true };
    m = value.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
    if (m) return { date: new Date(Number(m[3]), Number(m[2]) - 1, Number(m[1])), iso: false };
    return null;
};

const pad = (n: number) => String(n).padStart(2, '0');

// The due date in the same text form as the vaccination date it comes from.
export function addDays(base: unknown, days: number): string | null {
    const parsed = parse(base);
    if (!parsed || !Number.isFinite(days) || days < 1) return null;
    const d = new Date(parsed.date.getFullYear(), parsed.date.getMonth(), parsed.date.getDate() + days);
    return parsed.iso
        ? `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
        : `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()}`;
}

// The same day, whichever text form each of the two is in.
const sameDate = (a: unknown, b: unknown) =>
    (parse(a)?.date.getTime() ?? (a || null)) === (parse(b)?.date.getTime() ?? (b || null));

export function NextDueDateWidget({ config }: { config: Config }) {
    const dispatch = useDispatch();
    const { dataSourceRequestHandler } = useWidgetContext();
    const { widgetId, value } = useBaseWidget({ config: config as never });
    const offset = (config['widget-date-offset'] || {}) as Config;
    const inSettings = offset.days as Record<string, number> | undefined;
    const baseId = dialogSiblingId(widgetId, config['column-key'], offset.baseField || 'vaccination_date');
    const optionId = dialogSiblingId(widgetId, config['column-key'], offset.optionsField || 'vaccine_type');
    const base = useSelector((state: WidgetRootState) => (baseId ? state.widget?.values?.[baseId] : undefined));
    const option = useSelector((state: WidgetRootState) => (optionId ? state.widget?.values?.[optionId] : undefined));
    const [rows, setRows] = useState<ListValue[] | null>(null);
    // A window that opens with both fields filled shows a stored row.
    const stored = useRef(Boolean(base && option));
    const byHand = useRef<boolean | null>(null);
    // The date this widget last found or wrote.
    const seen = useRef<unknown>(null);

    useEffect(() => {
        if (!baseId || inSettings) return;
        let cancelled = false;
        void listValues(dataSourceRequestHandler as never, offset.listCode || 'VACCINE_TYPE').then((values) => {
            if (!cancelled) setRows(values);
        });
        return () => {
            cancelled = true;
        };
    }, [baseId, dataSourceRequestHandler, inSettings, offset.listCode]);

    useEffect(() => {
        if (!baseId || !(inSettings || rows)) return;
        const days = inSettings
            ? inSettings[String(option ?? '')]
            : rows?.find((r) => matches(r, option))?.attributes?.[offset.daysKey || 'interval_days'];
        const next = addDays(base, Number(days));
        if (!offset.changeable) {
            // With an interval the date is derived, as on save. Without one, only a
            // date this widget filled is cleared; a typed date is the user's.
            const current = value ? String(value) : null;
            if (next === current || (next === null && current !== seen.current)) return;
            seen.current = next;
            dispatch(setValue({ widgetId, value: next }));
            return;
        }
        if (byHand.current === null) byHand.current = stored.current ? !sameDate(value, next) : Boolean(value);
        else if (!sameDate(value, seen.current)) byHand.current = !sameDate(value, next);
        seen.current = value;
        if (byHand.current || sameDate(value, next)) return;
        seen.current = next;
        dispatch(setValue({ widgetId, value: next }));
    }, [base, baseId, dispatch, inSettings, offset.changeable, offset.daysKey, option, rows, value, widgetId]);

    return <DateInputWidget config={{ ...config, widget: 'date' } as never} />;
}
