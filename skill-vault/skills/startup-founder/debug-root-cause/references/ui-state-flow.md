# UI action has no effect: state-flow trace

Use when a button, toggle or form submit "does nothing" or leaves the UI inconsistent, although every function it calls exists, does not throw and returns the right type. These bugs survive ordinary debugging because each function works on its own; the defect is in the **interaction** between calls on shared state (a store, context, signals, reducer, observable).

## Step 1: map the store actions

Before tracing any handler, build a side-effect map of every action or setter in the stores the area uses:

```text
STORE: itemsStore
  setComposeMode(bool)   -> sets {composeMode}
  selectItem(item|null)  -> sets {selectedItem, selectedId, details, draft}
                            RESETS {composeMode: false, composeData: null}
  reset()                -> resets everything

DANGEROUS RESETS (actions that clear state they do not own):
  selectItem -> resets composeMode (owned by setComposeMode)
```

This map is the critical reference: a silent reset is invisible without it.

## Step 2: trace each touchpoint in call order

For the handler (`onClick`, `onSubmit`, `onChange`, effect):

1. List every call in order.
2. For each call: what state does it read, what does it write, what does it reset as a side effect?
3. Does a later call undo an earlier one?
4. Is the **final** state what the control's label promises?
5. Do async calls resolve in an order that changes the result?

```text
TOUCHPOINT: "New item" button in ItemList.tsx:88
  call 1: setComposeMode(true)  -> sets {composeMode: true}
  call 2: selectItem(null)      -> RESETS {composeMode: false}   <- CONFLICT
  EXPECTED: compose view opens
  ACTUAL: composeMode is false; nothing visible happens
  VERDICT: BUG (sequential undo)
```

## The six patterns

| Pattern | Shape | Check |
|---|---|---|
| Sequential undo | `setA(true); setB(null)` where B resets A | Side-effect map: does a later action reset an earlier field? |
| Async race | `fetchA().then(set({loading:false})); fetchB().then(set({loading:true}))` | Final state depends on which resolves first |
| Stale closure | `setCount(count + 1)` twice inside a callback capturing `count` | Use functional updates; check dependency lists |
| Missing transition | "Save" only validates; "Delete" sets a flag but never calls the API; the endpoint it calls was removed | Label promise versus actual side effects |
| Conditional dead path | `if (someState) doTheThing()` where `someState` is always false at that point | Value of the guard at call time |
| Effect interference | the handler sets X, an effect watching X resets it | Effects and subscriptions that write the same field |

## Report per finding

```text
STATE-FLOW-001: [CRITICAL | HIGH | MEDIUM | LOW]
  Touchpoint: <label> in <file:line>
  Pattern: <one of the six>
  Trace:
    1. <call> -> sets {field: value}
    2. <call> -> RESETS {field: value}   <- CONFLICT
  Expected: <what the label promises>
  Actual: <what happens>
  Fix: <specific change>
```

Every finding gets a regression test at the store or component seam (Phase 5).

## Scope control

The trace is expensive. Scope it:
- **Single touchpoint or page:** after a user reports a dead button or after building a new page.
- **Store-focused:** after changing a store action, trace every consumer of that action.
- **Whole app:** only after a large refactor of shared state. Map the stores first (it is shared input), then split pages across parallel read-only subagents.

Not for API-level bugs (wrong response shape, missing endpoint), styling or layout, or performance.
