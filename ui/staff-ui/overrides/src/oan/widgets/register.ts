import { widgetRegistry } from '@openg2p/registry-widgets';
import { installCalendarPopupFix } from './calendarPopup';
import { AgeWidget } from './AgeWidget';
import { AnimalPickerWidget } from './AnimalPickerWidget';
import { FilteredSelectWidget, OanSelectWidget } from './FilteredSelectWidget';
import { GeoPointWidget } from './GeoPointWidget';
import { NextDueDateWidget } from './NextDueDateWidget';
import { RecordLinkWidget } from './RecordLinkWidget';
import { SuggestedDateWidget } from './SuggestedDateWidget';
import { EthiopianTwinWidget } from './EthiopianTwinWidget';

// Native defaults remain registered; add only the domain widgets.
widgetRegistry.register({ widget: 'oan-ethiopian-twin', component: EthiopianTwinWidget as never });
widgetRegistry.register({ widget: 'oan-geo-point', component: GeoPointWidget as never });
// Event dialogs: the ear tag picked from this form's (or record's) animals, filling Species and Age.
widgetRegistry.register({ widget: 'oan-animal-picker', component: AnimalPickerWidget as never });
// Livestock Details dialog: Age follows the Date of Birth as it is typed.
widgetRegistry.register({ widget: 'oan-age', component: AgeWidget as never });
// Registration, Vaccination and Event date: today is suggested once, and a cleared date stays empty.
widgetRegistry.register({ widget: 'oan-suggested-date', component: SuggestedDateWidget as never });
// A dropdown that follows another column: the vaccines or breeds of the animal's species,
// Sex by the species' ear tag setting. Under "select" it takes over only the columns that
// carry its rules, so their table cells keep showing labels; the other names are kept for
// metadata that still uses them.
widgetRegistry.register({ widget: 'select', component: OanSelectWidget as never });
widgetRegistry.register({ widget: 'oan-filtered-select', component: FilteredSelectWidget as never });
widgetRegistry.register({ widget: 'oan-vaccine-select', component: FilteredSelectWidget as never });
// Vaccination dialog: Next Due Date from the vaccination date and the vaccine's interval.
widgetRegistry.register({ widget: 'oan-next-due-date', component: NextDueDateWidget as never });

// A read-only table cell asks the registry only for "parent-lookup" (both table widgets show
// every other custom widget as plain text), so the record number link takes that name: only
// columns marked "oan-record-register" change.
widgetRegistry.register({ widget: 'parent-lookup', component: RecordLinkWidget as never });

// Date fields in table dialogs: the calendar opens over the page instead of being cut off
// by the dialog's scrolling body (calendarPopup.ts).
installCalendarPopupFix();
