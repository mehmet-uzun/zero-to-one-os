# Forms

Form state rules that stay correct as forms grow. The React Hook Form specifics apply when that library is installed; the boundary rules (complete defaults, one empty sentinel, server re-validation) apply to every form library and to plain form actions.

## Contents

1. Choosing the approach
2. Reads are subscription decisions
3. Canonical form
4. Defaults, server data and reset
5. Controlled inputs never flip to undefined
6. Number inputs
7. Dirty state and change detection
8. Disabling and gating
9. Submit and mutations
10. Policy for existing forms

## 1. Choosing the approach

| Form | Approach |
|---|---|
| Simple, progressive enhancement, server-rendered | Native `<form action={serverAction}>` + `useActionState`; validate again on the server |
| Multi-step, field arrays, cross-field validation, dirty tracking | A form library (React Hook Form, TanStack Form) + schema resolver |
| Value drives other UI on every keystroke | Controlled input for that field only |

Rolling your own state for non-trivial forms is a maintenance trap. Always validate on the server too; client validation is UX, not security.

## 2. Reads are subscription decisions (React Hook Form)

Values live in refs; nothing re-renders unless a subscription says so.

| API | Re-renders | Use for |
|---|---|---|
| `useWatch({ control, name })` | only the caller | reactive reads anywhere |
| `useFormState({ control })` | only the caller | `isDirty`, `errors` outside the owner |
| `formState` destructured | the `useForm` owner | form state in the owner only |
| `form.watch(name)` | the whole form tree | avoid |
| `getValues()` | never | event handlers and submit only |
| `subscribe()` | none (callback) | side effects outside render, cleaned up in an effect |

- `form.watch()` and `form.formState` hoist their subscription to the owner wherever they are called. A child reading `form.watch('x')` off a prop works only because the whole tree re-renders, and silently goes stale once someone adds `memo`.
- `formState` is a Proxy: reading a property arms the subscription. Destructure it (`const { isDirty } = form.formState`); never pass the object around or read it behind a condition.
- In children pass `control`, not the whole `form`, and use `useWatch` / `useFormState`; inside `<FormProvider>` `useFormContext()` works too.
- Consume what you subscribe to; one read path per value per render; always pass `name` to `useWatch` (without it every keystroke re-renders).

## 3. Canonical form

Schema → inferred type → `useForm` with resolver and complete `defaultValues` → field components. Static parts at module level:

```tsx
const FormSchema = z.object({
  name: z.string().min(1, 'Name is required'),
  maxConnections: z
    .union([z.literal(''), z.coerce.number().gte(1, 'Must be at least 1')])
    .refine(v => v !== '', 'Max connections is required'),
})
type FormValues = z.infer<typeof FormSchema>
const defaultValues: FormValues = { name: '', maxConnections: '' }

const form = useForm<FormValues>({ resolver: zodResolver(FormSchema), defaultValues })
```

A submit button outside the `<form>` (dialog footer) uses `form={formId}`; mint the id with `useId()` if the component can mount twice.

## 4. Defaults, server data and reset

- `defaultValues` is complete: every field, no `undefined`. `isDirty`, `dirtyFields` and Cancel-reset all compare against it.
- Form filled from an API: use the `values` option (it resets when the query resolves), not an effect that calls `reset`. Add `resetOptions: { keepDirtyValues: true }` when a background refetch must not clobber edits; with field arrays, read `isDirty` or `dirtyFields` in the owner so array edits count as dirty.
- After a successful save, re-baseline: rely on query invalidation with `values`, or `reset(serverResponse)`; `reset(submittedValues)` only when the server stores exactly what was sent. A bare `reset()` reverts to the old defaults.
- Cancel calls `reset()`.

## 5. Controlled inputs never flip to undefined

React decides controlled vs uncontrolled per render. A value that becomes `undefined` flips modes and `reset()` stops clearing visible text. `value={field.value ?? undefined}` is a bug.

- Text: default `''`. Selects and radios: `''` or a real option. Checkboxes and switches: `false`.
- Normalize API `null` at the boundary (`x ?? ''` inbound, `'' → null` outbound). Never cover a `null` default with a placeholder that looks like a value.

## 6. Number inputs

Keep `''` as the empty sentinel and let the schema coerce (see the canonical form). If you read `e.target.valueAsNumber`, an empty or partial input gives `NaN`; guard it with the same sentinel:

```tsx
onChange={e => field.onChange(Number.isNaN(e.target.valueAsNumber) ? '' : e.target.valueAsNumber)}
```

If `null` already lives in form state, render with `value={field.value ?? ''}` and do not pass it through `z.coerce.number()` (`Number(null)` is `0`). One sentinel per field across defaults, schema, onChange, render and submit mapping.

## 7. Dirty state and change detection

- Save enabled only when dirty; Cancel shown only when dirty.
- Forms in sheets or dialogs guard dismissal (Cancel, Escape, backdrop) with a discard confirmation; skip the prompt after a successful submit.
- Show which fields changed from `dirtyFields`, not by hand-comparing defaults to watched values.
- Programmatic changes: `setValue('x', v, { shouldDirty: true, shouldValidate: true })`.

## 8. Disabling and gating

- If a field must not be edited (plan, permission, cooldown), disable the control itself; a notice next to an editable input gates nothing.
- Library-level `disabled: true` removes the value from submitted data. For visible-but-locked values that must be submitted, use the input's own `disabled`/`readOnly`, or the form-level `disabled` while an async action runs.

## 9. Submit and mutations

- `onSubmit` receives validated, typed data; do not re-read with `getValues()`.
- Success: toast, then re-baseline (section 4). Error: show the error, keep the user's input. Pass the mutation's pending flag to the button.
- Default validation mode `onSubmit` is right for most forms; choose another deliberately.
- Errors are announced: `role="alert"` or `aria-live`, `aria-invalid` on the control, `aria-describedby` to the message.

## 10. Policy for existing forms

New code follows these rules. When you modify existing form code, upgrade the fields and hooks you touch (for example convert a touched `form.watch` to `useWatch`) and list the anti-patterns you saw but did not change. Recommended lint rules when the library's ESLint plugin is installed: destructure `formState`, no nested-object `setValue`, warn on `watch`.
