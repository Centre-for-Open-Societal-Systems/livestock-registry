import assert from 'node:assert/strict';
import test from 'node:test';
import { translateDateErrorAction } from '../ui/staff-ui/overrides/src/shared/widgets/dateErrorGuard.ts';

function fakeStore() {
  const state = { widget: { errors: {} } };
  const dispatched = [];
  return {
    state,
    dispatched,
    getState: () => state,
    dispatch(action) {
      dispatched.push(action);
      if (action.type === 'widget/setError') state.widget.errors[action.payload.widgetId] = action.payload.errors;
      return action;
    },
  };
}

const translate = (action) => {
  if (action?.type !== 'widget/setError' || !Array.isArray(action.payload?.errors)) return action;
  return { ...action, payload: { ...action.payload, errors: action.payload.errors.map((message) =>
    message === 'validation_date_full' ? 'Enter the full date' : message) } };
};

test('date errors are translated before the single date-entry dispatch guard checks repeat messages', () => {
  const action = { type: 'widget/setError', payload: { widgetId: 'due_date', errors: ['validation_date_full'] } };
  const translated = translateDateErrorAction(action, translate);
  assert.deepEqual(translated.payload.errors, ['Enter the full date']);
  assert.equal(translateDateErrorAction({ type: 'other' }, translate).type, 'other');
});
