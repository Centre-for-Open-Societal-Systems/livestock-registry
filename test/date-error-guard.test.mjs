import assert from 'node:assert/strict';
import test from 'node:test';
import { installDateErrorGuard } from '../ui/staff-ui/overrides/src/shared/widgets/dateErrorGuard.ts';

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

test('repeated translated date errors do not dispatch, while changed and cleared errors do', () => {
  const store = fakeStore();
  const realDispatch = store.dispatch.bind(store);
  store.dispatch = (action) => realDispatch(translate(action));
  installDateErrorGuard(store, translate);
  const action = (errors) => ({ type: 'widget/setError', payload: { widgetId: 'due_date', errors } });

  store.dispatch(action(['validation_date_full']));
  assert.deepEqual(store.state.widget.errors.due_date, ['Enter the full date']);
  assert.equal(store.dispatched.length, 1);
  store.dispatch(action(['validation_date_full']));
  assert.equal(store.dispatched.length, 1);

  store.dispatch(action(['validation_date_range']));
  assert.equal(store.dispatched.length, 2);
  store.dispatch(action([]));
  assert.equal(store.dispatched.length, 3);
  assert.deepEqual(store.state.widget.errors.due_date, []);
});
