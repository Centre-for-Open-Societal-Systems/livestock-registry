'use client';

import { useEffect, useMemo } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { DateInputWidget, setValue, type WidgetRootState } from '@openg2p/registry-widgets';

type Config = Record<string, any>;

const pad = (n: number) => String(n).padStart(2, '0');

/*
 * A date that suggests today: Registration, Vaccination and Event date, in their row windows. With the default "today"
 * the package's own date box fills in today whenever it is empty, so a date that somebody cleared came back as today and
 * was saved. Here today is suggested once: a new row starts with the word "today", and only that word becomes a date. An
 * empty date stays empty, in a new row and in a stored one, and the field's own rule decides whether it may be saved.
 *
 * Metadata: "widget": "oan-suggested-date", "widget-data-default": "today"
 */
export function SuggestedDateWidget({ config }: { config: Config }) {
    const dispatch = useDispatch();
    const widgetId = config['widget-id'] as string;
    const value = useSelector((state: WidgetRootState) => state.widget?.values?.[widgetId]);
    const plain = useMemo(() => ({ ...config, widget: 'date', 'widget-data-default': undefined }), [config]);

    useEffect(() => {
        if (value !== 'today') return;
        const now = new Date();
        dispatch(setValue({ widgetId, value: `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}` }));
    }, [dispatch, value, widgetId]);

    return <DateInputWidget config={plain as never} />;
}
