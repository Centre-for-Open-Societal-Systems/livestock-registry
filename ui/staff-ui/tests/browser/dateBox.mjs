// Types dates with real key presses in a real browser, in the intake form, a row window and the edit window.
// Run it after every change to dateEntry.ts, SuggestedDateWidget.tsx or NextDueDateWidget.tsx in overrides/src/oan/widgets:
//   APP=<staff UI with node_modules> PLAYWRIGHT=<folder of playwright-core> CHROME=<chrome> node tests/browser/dateBox.mjs [intake|row|edit|today|calving|due]
// ONLY=<words of a case> runs some of them, ALL=1 lists the passed ones too. PACKAGE=<index.esm.js of another
// @openg2p/registry-widgets> runs them with that one: from 1.2.0 on, a date box is three boxes for its parts.
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const app = path.resolve(process.env.APP);
const overrides = path.resolve(here, '../../overrides/src');
const load = (folder, name) => createRequire(path.join(folder, 'package.json'))(name);
const esbuild = load(app, 'esbuild');
const { chromium } = load(path.resolve(process.env.PLAYWRIGHT), path.resolve(process.env.PLAYWRIGHT));

const out = fs.mkdtempSync(path.join(os.tmpdir(), 'date-box-'));
await esbuild.build({
    entryPoints: [path.join(here, 'dateBox.page.tsx')], bundle: true, outfile: path.join(out, 'app.js'), jsx: 'automatic', logLevel: 'error',
    define: { 'process.env.NODE_ENV': '"development"', 'process.env': '{}' }, nodePaths: [path.join(app, 'node_modules')],
    loader: { '.png': 'dataurl', '.svg': 'dataurl' }, tsconfigRaw: { compilerOptions: { jsx: 'react-jsx' } },
    plugins: [{ name: 'app', setup(build) {
        if (process.env.PACKAGE) build.onResolve({ filter: /^@openg2p\/registry-widgets$/ }, () => ({ path: path.resolve(process.env.PACKAGE) }));
        const stubs = { config: 'const c = { config: {} }; export const useRuntimeConfig = () => c;', image: 'export default () => null;' };
        build.onResolve({ filter: /RuntimeConfigContext$/ }, () => ({ path: 'config', namespace: 'stub' }));
        build.onResolve({ filter: /^next\/image$/ }, () => ({ path: 'image', namespace: 'stub' }));
        build.onLoad({ filter: /.*/, namespace: 'stub' }, (file) => ({ contents: stubs[file.path] }));
        // Our files lie over the platform's, as in the image.
        build.onResolve({ filter: /^(@\/|\.)/ }, (file) => {
            const from = [overrides, path.join(app, 'src')].find((base) => file.resolveDir.startsWith(base));
            if (!from && !file.path.startsWith('@/')) return undefined;
            const name = file.path.startsWith('@/') ? file.path.slice(2) : path.relative(from, path.resolve(file.resolveDir, file.path));
            for (const base of [overrides, path.join(app, 'src')]) for (const end of ['', '.ts', '.tsx', '/index.ts', '/index.tsx']) {
                const found = path.join(base, name + end);
                if (fs.existsSync(found) && fs.statSync(found).isFile()) return { path: found };
            }
            return undefined;
        });
    } }],
});
const page404 = '<!doctype html><link rel="stylesheet" href="/app.css"><style>.fixed[class*="z-[200]"]{position:fixed}</style><div id="root"></div><script src="/app.js"></script>';
const server = http.createServer((request, response) => {
    const file = path.join(out, path.basename(new URL(request.url, 'http://x').pathname) || 'none');
    response.setHeader('Content-Type', file.endsWith('.js') ? 'text/javascript' : file.endsWith('.css') ? 'text/css' : 'text/html');
    response.end(/\.(js|css)$/.test(file) ? (fs.existsSync(file) ? fs.readFileSync(file) : '') : page404);
}).listen(0, '127.0.0.1');
await new Promise((done) => server.once('listening', done));
const browser = await chromium.launch({ executablePath: process.env.CHROME, headless: true, args: ['--lang=en-GB'] });

let failed = 0, count = 0;
const FULL = 'Enter the full date';
const PLACES = ['intake', 'row', 'edit'];
const only = process.argv[2];

async function run(place, stored, title, steps, extra = '') {
    if (process.env.ONLY && !title.includes(process.env.ONLY)) return;
    const context = await browser.newContext({ locale: 'en-GB', viewport: { width: 1280, height: 900 } });
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    const problems = [];
    const inWindow = !['intake', 'edit'].includes(place);
    page.on('pageerror', (error) => problems.push(`page error ${String(error).slice(0, 120)}`));
    const BOX = 'input[type="date"], input[placeholder="DD"]';
    const boxes = page.locator(inWindow ? `.dialog-table-modal :is(${BOX})` : place === 'edit' ? `.edit-controls-container >> xpath=ancestor::*[.//input[@type="date" or @placeholder="DD"]][1] >> ${BOX}` : BOX);
    let box = boxes.first();
    const parts = async () => await box.getAttribute('placeholder') === 'DD';
    const inBox = async () => await parts() ? box.evaluate((day) => ['YYYY', 'MM', 'DD'].map((part) => day.parentElement.querySelector(`[placeholder="${part}"]`).value).filter(Boolean).join('-')) : box.inputValue();
    const saveButton = page.locator(inWindow ? '.dialog-table-modal .mt-6 button:last-child' : place === 'edit' ? '.edit-controls-buttons button:last-child' : '.intake-form-save-btn').first();
    const wait = () => page.waitForTimeout(60);
    const see = async (what, wanted, got) => { if (JSON.stringify(wanted) !== JSON.stringify(got)) problems.push(`${what}: ${JSON.stringify(got)}, not ${JSON.stringify(wanted)}`); };
    const saved = () => page.evaluate((where) => {
        if (where) return document.querySelector('.dialog-table-modal') ? undefined : (Object.values(window.store.getState().widget.values['date-box'].rows).at(-1).born ?? '');
        const last = window.saves.at(-1);
        if (!last) return undefined;
        const text = JSON.stringify(last);
        return /"born":(?:"([^"]*)"|null)/.exec(text)?.[1] ?? '';
    }, inWindow);
    const act = {
        page, parts,
        get box() { return box; },
        date: (number) => { box = boxes.nth(number); },
        reopen: async () => { await page.getByRole('button', { name: /edit/i }).first().click(); await box.waitFor(); await wait(); },
        row: () => page.evaluate(() => document.querySelector('.dialog-table-modal') ? undefined : window.store.getState().widget.values['date-box'].rows.at(-1)),
        see,
        day: async () => { const size = await box.boundingBox(); await page.mouse.click(size.x + (await parts() ? size.width / 2 : 16), size.y + size.height / 2); },
        type: (keys) => page.keyboard.type(keys, { delay: 12 }),
        over: async (keys) => { await act.day(); await act.type(keys); },
        press: async (...keys) => { for (const key of keys) await page.keyboard.press(key, { delay: 5 }); },
        empty: async () => { await act.day(); await act.press('Backspace', 'ArrowRight', 'Backspace', 'ArrowRight', 'Backspace'); },
        rename: async (name = 'B') => page.locator(inWindow ? '.dialog-table-modal input[type="text"]' : place === 'edit' ? '.edit-controls-container >> xpath=ancestor::*[.//input[@type="date" or @placeholder="DD"]][1] >> input[type="text"]' : 'input[type="text"]').first().fill(name),
        leave: async () => { await page.mouse.click(3, 3); await wait(); },
        // Where the button is when the mouse goes down, as a person clicks: nothing waits for it to be enabled.
        save: async () => { const size = await saveButton.boundingBox(); await page.mouse.click(size.x + size.width / 2, size.y + size.height / 2, { delay: 40 }); await wait(); await wait(); },
        onSave: () => saveButton.evaluate((button) => document.activeElement === button),
        value: async (wanted) => see('box', wanted, await inBox()),
        message: async (wanted) => { const all = await page.locator('.owt-field-error').allTextContents(); await see('message', wanted, [...new Set(all)].join('|')); },
        sent: async (wanted) => see('sent', wanted, await saved()),
    };
    try {
        await page.goto(`http://127.0.0.1:${server.address().port}/?place=${place}&stored=${stored}${extra ? `&${extra}` : ''}`, { timeout: 30000 });
        if (place === 'edit' || place === 'due-edit') await page.getByRole('button', { name: /edit/i }).first().click();
        if (inWindow) await page.getByRole('button', { name: (['new', 'calving'].includes(place) || (['due', 'due-edit'].includes(place) && !stored)) ? /add/i : /edit/i }).first().click();
        await box.waitFor();
        await steps(act);
    } catch (error) { problems.push(String(error).split('\n')[0]); }
    count++;
    if (problems.length) { failed++; console.log(`FAIL ${place}, ${stored || 'empty'}: ${title}\n     ${problems.join('\n     ')}`); } else if (process.env.ALL) console.log(`ok   ${place}, ${stored || 'empty'}: ${title}`);
    await context.close();
}

const jobs = [];
for (const place of only ? PLACES.filter((one) => one === only) : PLACES) for (const stored of ['1985-10-05', '']) {
    const add = (title, steps) => jobs.push(() => run(place, stored, title, steps));
    const HALF = '220119';
    add('a full date, then Save', async (a) => { await a.over('12031987'); await a.leave(); await a.value('1987-03-12'); await a.message(''); await a.save(); await a.sent('1987-03-12'); });
    add('a full date, Save straight from the box', async (a) => { await a.over('12031987'); await a.save(); await a.sent('1987-03-12'); });
    add('half a date: the message, nothing sent', async (a) => {
        await a.over(HALF); await a.leave(); await a.value(stored); await a.message(FULL); await a.save(); await a.sent(undefined);
        // A grey Save, in the edit window of 1.2.0, lets the message go when it is pressed.
        await a.message(place === 'edit' && await a.parts() ? '' : FULL);
    });
    add('half a date, Save straight from the box', async (a) => { await a.over(HALF); await a.save(); await a.sent(undefined); await a.value(stored); await a.message(FULL); });
    add('half a date beside another change: one Save waits, the next goes through', async (a) => {
        await a.rename(); await a.over(HALF); await a.leave(); await a.message(FULL); await a.save(); await a.sent(undefined); await a.save(); await a.sent(stored);
    });
    add('half a date, left with the Tab key', async (a) => {
        await a.over(HALF); await a.press('Tab', 'Tab'); await a.page.waitForTimeout(100); await a.value(stored); await a.message(FULL); await a.save(); await a.sent(undefined);
    });
    add('half a date, left through the calendar button', async (a) => {
        if (!await a.parts()) return;
        await a.over(HALF); await a.box.locator('xpath=../button').click(); await a.leave(); await a.leave(); await a.value(stored); await a.message(FULL); await a.save(); await a.sent(undefined);
    });
    if (stored) add('half a date, then one picked in the calendar', async (a) => {
        if (!await a.parts()) return;
        await a.over(HALF); await a.box.locator('xpath=../button').click();
        await a.page.getByText('15', { exact: true }).last().click(); await a.page.getByRole('button', { name: 'common.ok' }).click();
        await a.leave(); await a.value('1985-10-15'); await a.message(''); await a.save(); await a.sent('1985-10-15');
    });
    if (place === 'edit') add('half a date, then Save with the keyboard alone', async (a) => {
        const parts = await a.parts();
        await a.rename(); await a.over(HALF); await a.press('Tab', 'Tab'); await a.page.waitForTimeout(100); await a.message(FULL);
        for (let time = 0; time < 20 && !await a.onSave(); time++) { await a.press('Tab'); await a.page.waitForTimeout(30); }
        await a.press('Enter'); await a.page.waitForTimeout(150);
        if (!parts) { await a.sent(undefined); for (let time = 0; time < 20 && !await a.onSave(); time++) await a.press('Tab'); await a.press('Enter'); await a.page.waitForTimeout(150); }
        await a.sent(stored);
    });
    for (const times of [1, 2]) {
        add(`the message ${times} time(s), then a whole new date at once`, async (a) => {
            for (let time = 0; time < times; time++) { await a.over(HALF); await a.leave(); await a.message(FULL); }
            await a.over('12031987'); await a.value('1987-03-12'); await a.leave(); await a.value('1987-03-12'); await a.message(''); await a.save(); await a.sent('1987-03-12');
        });
        add(`the message ${times} time(s), then a whole new date and Save straight from the box`, async (a) => {
            for (let time = 0; time < times; time++) { await a.over(HALF); await a.leave(); await a.message(FULL); }
            await a.over('22011990'); await a.save(); await a.sent('1990-01-22');
        });
    }
    add('the message after Save, then a whole new date', async (a) => { await a.over(HALF); await a.save(); await a.message(FULL); await a.over('12031987'); await a.leave(); await a.value('1987-03-12'); await a.message(''); await a.save(); await a.sent('1987-03-12'); });
    add('only the day deleted', async (a) => {
        if (!stored) { await a.over('12031987'); await a.leave(); }
        await a.day(); await a.press('Backspace'); await a.leave(); await a.value(stored || '1987-03-12'); await a.message(FULL);
    });
    add('all deleted, then left', async (a) => {
        if (!stored) await a.over('12031987');
        await a.empty(); await a.leave(); await a.value(''); await a.message('');
        if (stored) { await a.save(); await a.sent(''); }
    });
    add('all deleted, Save straight from the box', async (a) => {
        if (!stored) { await a.over('12031987'); await a.leave(); }
        await a.empty(); await a.save(); await a.message(''); if (stored) await a.sent('');
    });
    add('a date in the future', async (a) => { await a.over('12032090'); await a.leave(); await a.message('Date must be in the past'); await a.save(); await a.sent(undefined); });
    add('a future date, then a right one', async (a) => { await a.over('12032090'); await a.leave(); await a.over('12031987'); await a.leave(); await a.message(''); await a.save(); await a.sent('1987-03-12'); });
    // The platform drops the limits of a field in a row window.
    if (place !== 'row') add('a date that is too early', async (a) => { await a.over('12031700'); await a.leave(); await a.message('Date must be on or after 1900-01-01'); await a.save(); await a.sent(undefined); });
    add('cleared with the button in the calendar', async (a) => {
        if (!stored) { await a.over('12031987'); await a.leave(); }
        // The calendar opens on the grid of days; Clear is the next stop of the Tab key.
        if (await a.parts()) {
            await a.box.locator('xpath=../button').click();
            for (const name of ['common.clear', 'common.ok']) await a.page.getByRole('button', { name }).click();
        } else {
            await a.day(); await a.press('Alt+ArrowDown'); await a.page.waitForTimeout(700);
            await a.press('Tab', 'Enter');
        }
        await a.page.waitForTimeout(200);
        await a.leave(); await a.value(''); await a.message('');
        if (stored) { await a.save(); await a.sent(''); }
    });
}
// A date that suggests today: in a new row (required there), and in a stored row without a date.
if (!only || only === 'today') {
    const now = new Date();
    const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    const add = (title, steps) => jobs.push(() => run('new', '', title, steps));
    add('a new row suggests today and saves it', async (a) => { await a.value(today); await a.rename(); await a.save(); await a.sent(today); });
    add('today typed over', async (a) => { await a.over('10072019'); await a.leave(); await a.value('2019-07-10'); await a.save(); await a.sent('2019-07-10'); });
    const refused = async (a) => { await a.page.waitForTimeout(100); await a.value(''); await a.save(); await a.sent(undefined); await a.value(''); };
    add('all parts deleted: stays empty and is refused', async (a) => { await a.over('10072019'); await a.leave(); await a.empty(); await a.leave(); await refused(a); });
    add('today deleted: stays empty and is refused', async (a) => { await a.empty(); await a.leave(); await refused(a); });
    add('deleted, then a date typed', async (a) => { await a.empty(); await a.leave(); await refused(a); await a.over('10072019'); await a.leave(); await a.save(); await a.sent('2019-07-10'); });
    add('cleared with the button in the calendar: stays empty and is refused', async (a) => {
        if (await a.parts()) {
            await a.box.locator('xpath=../button').click();
            for (const name of ['common.clear', 'common.ok']) await a.page.getByRole('button', { name }).click();
        } else { await a.day(); await a.press('Alt+ArrowDown'); await a.page.waitForTimeout(700); await a.press('Tab', 'Enter'); }
        await a.page.waitForTimeout(200); await a.leave(); await refused(a);
    });
    for (const [typed, date] of [['27102016', '2016-10-27'], ['14112019', '2019-11-14'], ['23052020', '2020-05-23']]) {
        add(`the message, then ${typed}`, async (a) => { await a.over('220119'); await a.leave(); await a.message(FULL); await a.over(typed); await a.value(date); await a.leave(); await a.message(''); await a.save(); await a.sent(date); });
    }
    add('the message, then a date typed with half a second between the keys', async (a) => {
        await a.over('220119'); await a.leave(); await a.message(FULL); await a.day();
        for (const key of '27102016') { await a.press(key); await a.page.waitForTimeout(500); }
        await a.leave(); await a.value('2016-10-27'); await a.message(''); await a.save(); await a.sent('2016-10-27');
    });
    add('cleared, half a date, the message, then a whole one', async (a) => {
        await a.empty(); await a.leave(); await a.over('220119'); await a.leave(); await a.value(''); await a.message(FULL); await a.over('27102016'); await a.leave(); await a.save(); await a.sent('2016-10-27');
    });
    jobs.push(() => run('old', '', 'a stored row without a date gets none', async (a) => { await a.value(''); await a.rename(); await a.save(); await a.sent(''); }));
    jobs.push(() => run('old', '1985-10-05', 'a stored date deleted stays deleted', async (a) => { await a.value('1985-10-05'); await a.empty(); await a.leave(); await a.save(); await a.sent(''); }));
}
// A date suggested from another one, which can be changed: Expected Calving Date.
if (!only || only === 'calving') {
    const add = (title, steps) => jobs.push(() => run('calving', '', title, steps));
    const bred = async (a, keys) => { a.date(0); await a.over(keys); await a.leave(); a.date(1); };
    const start = async (a) => { await a.rename('CATTLE'); await bred(a, '10072019'); await a.value('2020-04-18'); };
    const store = async (a, due) => { await a.save(); await a.see('due', due, (await a.row())?.due || ''); };
    const again = async (a, due) => { await store(a, due); a.date(1); await a.reopen(); await a.value(due); };
    add('suggested, saved and reopened', async (a) => { await start(a); await again(a, '2020-04-18'); await store(a, '2020-04-18'); });
    add('nothing changed by hand: follows the first date, also after reopening', async (a) => {
        await start(a); await bred(a, '20072019'); await a.value('2020-04-28'); await again(a, '2020-04-28'); await bred(a, '10072019'); await a.value('2020-04-18'); await store(a, '2020-04-18');
    });
    add('follows the species, and is empty for one without a period', async (a) => {
        await start(a); await a.rename('GOATS'); await a.leave(); await a.value('2019-12-07'); await a.rename('OTHER'); await a.leave(); await a.value(''); await store(a, '');
    });
    add('changed by hand: stays, also after reopening and a new first date', async (a) => {
        await start(a); await a.over('01052020'); await a.leave(); await a.value('2020-05-01'); await bred(a, '12072019'); await a.value('2020-05-01');
        await again(a, '2020-05-01'); await bred(a, '20072019'); await a.value('2020-05-01'); await store(a, '2020-05-01');
    });
    add('changed by hand, Save straight from the box', async (a) => { await start(a); await a.over('01052020'); await store(a, '2020-05-01'); });
    add('cleared: stays empty, also after reopening and a new first date', async (a) => {
        await start(a); await a.empty(); await a.leave(); await a.value(''); await bred(a, '12072019'); await a.value('');
        await again(a, ''); await bred(a, '20072019'); await a.value(''); await store(a, '');
    });
    add('cleared, then a date typed', async (a) => { await start(a); await a.empty(); await a.leave(); await a.over('01052020'); await a.leave(); await again(a, '2020-05-01'); });
    add('typed back to the suggestion: follows again', async (a) => {
        await start(a); await a.over('01052020'); await a.leave(); await a.over('18042020'); await a.leave(); await bred(a, '20072019'); await a.value('2020-04-28'); await store(a, '2020-04-28');
    });
    add('half a date: the suggestion stays, with the message', async (a) => {
        await start(a); await a.over('220119'); await a.leave(); await a.value('2020-04-18'); await a.message(FULL); await bred(a, '20072019'); await a.value('2020-04-28');
    });
    add('typed first, before the other fields: stays', async (a) => { a.date(1); await a.over('01052020'); await a.leave(); await a.rename('CATTLE'); await bred(a, '10072019'); await a.value('2020-05-01'); await store(a, '2020-05-01'); });
}
// Next due date is calculated from vaccination date and vaccine interval, and is read only.
if (!only || only === 'due') {
    const HELP = 'Calculated from the vaccination date and the vaccine. It cannot be changed here.';
    const pad = (n) => String(n).padStart(2, '0');
    const now = new Date();
    const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
    const todayPlus30 = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 30);
    const todayPlus30Display = `${pad(todayPlus30.getDate())}/${pad(todayPlus30.getMonth() + 1)}/${todayPlus30.getFullYear()}`;
    const vaccineOf = (a) => a.page.locator('.dialog-table-modal [data-widget-id$="-vaccine_type"] select');
    const dueWrap = (a) => a.page.locator('.dialog-table-modal [data-widget-id$="-next_due_date"]');
    const dueEcWrap = (a) => a.page.locator('.dialog-table-modal [data-widget-id$="-next_due_date_ec"]');
    const dueText = (a) => dueWrap(a).locator('.owt-text').textContent();
    const dueEcText = (a) => dueEcWrap(a).locator('.owt-text').textContent();
    const waitDue = () => new Promise((r) => setTimeout(r, 150));
    const fill = async (a, vaccine, keys) => {
        await vaccineOf(a).selectOption(vaccine);
        if (keys) { a.date(0); await a.over(keys); await a.leave(); }
        await waitDue();
    };
    for (const place of ['due', 'due-edit']) {
        const add = (title, steps) => jobs.push(() => run(place, '', title, steps));
        const addStored = (stored, extra, title, steps) => jobs.push(() => run(place, stored, title, steps, extra));
        add('Gregorian and Ethiopian due dates are read only and open no picker', async (a) => {
            await fill(a, 'VACCINE_A', '01012020');
            await a.see('due before typing', '31/01/2020', await dueText(a));
            await a.see('due_ec before typing', '2012-05-22', await dueEcText(a));
            await a.see('due inputs', 0, await dueWrap(a).locator('input, textarea, select, [contenteditable]').count());
            await a.see('due buttons', 0, await dueWrap(a).locator('button').count());
            await a.see('due_ec inputs', 0, await dueEcWrap(a).locator('input, textarea, select, [contenteditable]').count());
            await a.see('due_ec buttons', 0, await dueEcWrap(a).locator('button').count());
            for (const [label, target] of [['due', dueWrap(a).locator('.owt-text')], ['due_ec', dueEcWrap(a).locator('.owt-text')]]) {
                await target.click({ force: true });
                await a.type('15052025');
                await a.press('Backspace', 'Delete', 'Alt+ArrowDown');
                await a.leave();
                await a.see(`${label} picker count`, 0, await a.page.locator('.react-datepicker, [role="dialog"][aria-label*="calendar" i]').count());
            }
            await a.see('due after typing', '31/01/2020', await dueText(a));
            await a.see('due_ec after typing', '2012-05-22', await dueEcText(a));
        });
        add('help text is visible under Next due date', async (a) => {
            await a.see('help text visible', true, await dueWrap(a).getByText(HELP, { exact: true }).isVisible());
        });
        add('calculated due date follows vaccination date and vaccine interval', async (a) => {
            await fill(a, 'VACCINE_A', '01012020');
            await a.see('VACCINE_A 01/01/2020', '31/01/2020', await dueText(a));
            await a.see('VACCINE_A 01/01/2020 ec', '2012-05-22', await dueEcText(a));
            await vaccineOf(a).selectOption('VACCINE_B');
            await waitDue();
            await a.see('VACCINE_B 01/01/2020', '31/03/2020', await dueText(a));
            await a.see('VACCINE_B 01/01/2020 ec', '2012-07-22', await dueEcText(a));
            await fill(a, 'VACCINE_B', '10052020');
            await a.see('VACCINE_B 10/05/2020', '08/08/2020', await dueText(a));
            await vaccineOf(a).selectOption('VACCINE_A');
            await waitDue();
            await a.see('VACCINE_A 10/05/2020', '09/06/2020', await dueText(a));
        });
        add('vaccine without interval clears due date', async (a) => {
            await fill(a, 'VACCINE_A', '01012020');
            await a.see('with interval', '31/01/2020', await dueText(a));
            await vaccineOf(a).selectOption('VACCINE_NONE');
            await waitDue();
            await a.see('without interval', '-', await dueText(a));
            await a.see('without interval ec', '', await dueEcText(a));
        });
        add('new row before and after vaccination date and vaccine are filled', async (a) => {
            a.date(0);
            await a.see('initial vaccination date', today, await a.box.inputValue());
            await a.see('initial vaccine', '', await vaccineOf(a).inputValue());
            await a.see('initial due', '-', await dueText(a));
            await a.see('initial due_ec', '', await dueEcText(a));
            await vaccineOf(a).selectOption('VACCINE_A');
            await waitDue();
            await a.see('after vaccine only', todayPlus30Display, await dueText(a));
            await fill(a, 'VACCINE_A', '01012020');
            await a.see('after vaccine and date', '31/01/2020', await dueText(a));
            await a.see('after vaccine and date ec', '2012-05-22', await dueEcText(a));
        });
        add('saving a new row sends the calculated due date', async (a) => {
            await fill(a, 'VACCINE_A', '01012020');
            await a.save();
            await a.message('');
            await a.see('next_due_date', '2020-01-31', (await a.row())?.next_due_date ?? '');
        });
        addStored('2020-01-01', 'vaccine=VACCINE_A&next=2020-01-31', 'stored row with due date opens and saves without error', async (a) => {
            await waitDue();
            await a.see('opened due', '31/01/2020', await dueText(a));
            await a.see('opened due_ec', '2012-05-22', await dueEcText(a));
            await a.save();
            await a.message('');
            await a.see('next_due_date', '2020-01-31', (await a.row())?.next_due_date ?? '');
        });
        addStored('2020-01-01', 'vaccine=VACCINE_NONE', 'stored row without due date opens and saves without error', async (a) => {
            await waitDue();
            await a.see('opened due', '-', await dueText(a));
            await a.see('opened due_ec', '', await dueEcText(a));
            await a.save();
            await a.message('');
            await a.see('next_due_date', '', (await a.row())?.next_due_date ?? '');
        });
    }
}
await Promise.all(Array.from({ length: Number(process.env.JOBS ?? 6) }, async () => { for (let job; (job = jobs.shift());) await job(); }));
await browser.close();
server.close();
fs.rmSync(out, { recursive: true, force: true });
console.log(`${count} cases, ${failed} failed`);
process.exit(failed ? 1 : 0);
