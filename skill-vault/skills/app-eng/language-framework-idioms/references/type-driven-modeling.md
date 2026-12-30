# Type-driven domain modeling (Python, TypeScript, Go, Rust)

Use when a change introduces identifiers, units, validated values or state variants. The principle is one: make illegal states unrepresentable, parse untrusted input once at the boundary, and let the compiler or type checker reject the rest. Follow the repository's existing conventions first; apply this where the codebase has no better local pattern. Library names below are examples, not requirements: keep the project's own validation and HTTP libraries.

## Principles

1. **Distinct concepts get distinct types.** A user id is not a string; seconds are not milliseconds. Swapping them must be a type error.
2. **Parse, do not validate.** Untrusted input becomes a typed value exactly once (request, config, file, external response). Inside the boundary, code takes typed values and never re-checks them.
3. **Exhaustive variant handling.** Tagged unions and enums are matched exhaustively, so a new variant breaks every handler at compile or lint time. `if/elif` chains on a tag silently swallow new variants.
4. **No unproven escape hatches.** No cast to the top type, no ignore comment, no non-null assertion to paper over a contract that should be in the types. If one is unavoidable, add the reason on the same line.
5. **Trust the guarantees the types give.** No null check for a value proven non-null, no try/except around code that cannot raise.

Skip the ceremony when the value lives in one function and never crosses a boundary, or when the wrapper would add no behaviour or invariant. The break-even for a wrapper is about three uses in different functions, or any use at an API boundary.

## Recipes by language

| Need | Python | TypeScript | Go | Rust |
|---|---|---|---|---|
| Distinct id or unit | `UserId = NewType("UserId", int)` | `type UserId = Brand<string, "UserId">` (see below) | `type UserID string` plus constructor | tuple struct `struct UserId(Uuid);` |
| Validated value | Pydantic model, or a class whose only constructor validates; `TypeGuard` for narrowing | schema parse (Zod and similar) with `.brand()`; one parse function per value | struct with unexported field plus `NewEmail(s) (Email, error)`; `UnmarshalJSON` routes through it | private field plus `TryFrom<String>`; `#[serde(try_from = "String")]` |
| Closed set of constants | `StrEnum` / `IntEnum` with `@unique` | `as const` array or object plus derived union (prefer over `enum` unless the codebase already uses it) | named constants of one type, `exhaustive` linter | `enum` |
| Sum type | `match` with `case _: assert_never(x)` | discriminated union plus `switch` with `assertNever` default | sealed interface (unexported method) plus type switch plus the `exhaustive` linter | `enum` and `match`, no `_` arm on business enums |
| Immutable data | `@dataclass(frozen=True, slots=True)` | `readonly` fields and `readonly T[]` | unexported fields, value receivers | no `let mut` unless mutation is the purpose |
| Narrowing | `isinstance`, `is None`, `TypeGuard`, `TypeIs` (3.13+) | `typeof`, `in`, discriminant, custom `value is T` guard | comma-ok type assertion, `errors.As` | `let ... else`, `matches!` |

### Python

```python
from typing import NewType, Final, assert_never
from enum import StrEnum, unique

UserId = NewType("UserId", int)
MAX_RETRIES: Final = 3

@unique
class Role(StrEnum):
    ADMIN = "admin"
    USER = "user"

def label(role: Role) -> str:
    match role:
        case Role.ADMIN:
            return "Administrator"
        case Role.USER:
            return "User"
        case _:
            assert_never(role)
```

- Write unions as `X | None`, not `Optional[X]`; name a union used more than once (`type JsonValue = ...` on 3.12+, `TypeAlias` before).
- `TypeGuard` narrows only the true branch; `TypeIs` (3.13+) narrows both. Check the project's Python version before using either.
- Public signatures carry no `Any`; a function returning a bare `dict` should return a `TypedDict`, dataclass or model.

### TypeScript

```ts
declare const brand: unique symbol
type Brand<T, B extends string> = T & { readonly [brand]: B }
type UserId = Brand<string, "UserId">
type Seconds = Brand<number, "Seconds">

const ROLES = ["admin", "user", "guest"] as const
type Role = (typeof ROLES)[number]

type Result =
  | { readonly kind: "found"; readonly user: User }
  | { readonly kind: "missing"; readonly id: UserId }

function assertNever(x: never): never {
  throw new Error(`Unexpected value: ${JSON.stringify(x)}`)
}
function show(r: Result): string {
  switch (r.kind) {
    case "found": return r.user.name
    case "missing": return `No user ${r.id}`
    default: return assertNever(r)
  }
}
```

- Brand at the boundary only: the schema parse returns the branded type; inside, no `as UserId`.
- `satisfies` checks a value against a type without widening it; `as const` freezes literals; `import type` keeps type-only imports out of the runtime.
- `strict: true` alone is not strict: see [strict-toolchain.md](strict-toolchain.md) for the extra flags.

### Go

```go
type Email struct{ raw string } // unexported: only NewEmail can build one

var ErrInvalidEmail = errors.New("invalid email")

func NewEmail(s string) (Email, error) {
	s = strings.ToLower(strings.TrimSpace(s))
	if !emailRe.MatchString(s) {
		return Email{}, ErrInvalidEmail
	}
	return Email{raw: s}, nil
}

func (e *Email) UnmarshalJSON(b []byte) error { /* decode string, call NewEmail, assign */ }
```

- A named type blocks accidental mixing but not explicit conversion (`UserID(orderIDString)`), so pair it with a constructor for anything that has an invariant. The zero value of such a struct is still reachable: document that functions never receive it, and add `IsZero()` if needed.
- Sum types: an interface with an unexported method, consumed by a type switch whose `default` panics or errors; enable the `exhaustive` linter so a new variant fails lint. Use value or pointer receivers consistently, or the type switch silently misses cases.
- Generics (1.18+) are for the same code over different types (`cmp.Ordered`, `slices`, `maps`); for different behaviour behind a contract use an interface. Avoid `any` in handler, service and store signatures.
- Pointer rules: never copy a type containing a mutex; keep receivers consistent per type; pick one convention for absence (nil pointer or zero value).

### Rust

- IDs: `#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)] #[serde(transparent)] struct UserId(Uuid);` keeps JSON and SQL identical to the bare value.
- Units: `Quantity<Unit>` with `PhantomData<Unit>` and zero-sized tag types (`Meters`, `Feet`); implement `Add` for the same unit only; conversions are named methods, never `From`/`Into` between units. Currency works the same way, converting through an explicit `Rate<From, To>`.
- Validated newtype: private field, one fallible constructor, every other entry point routes through it:

```rust
#[derive(Debug, Clone, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
#[serde(try_from = "String", into = "String")]
pub struct Email(String);

impl TryFrom<String> for Email {
    type Error = InvalidEmail;
    fn try_from(raw: String) -> Result<Self, Self::Error> {
        match raw.split_once('@') {
            Some((user, host)) if !user.is_empty() && host.contains('.') => Ok(Self(raw)),
            _ => Err(InvalidEmail(raw)),
        }
    }
}
```

  Never add `impl From<String> for Email`: an infallible conversion into an invariant-bearing type is a bypass. A domain newtype never implements `Deref` to its inner type.
- Other wrappers that remove a runtime check: `NonEmptyVec<T>` (head plus tail, so `first()` returns `&T`), byte offset vs char offset, `ProjectRel` vs `HomeRel` paths. Sealed traits (private `Sealed` supertrait) close a trait to downstream implementors.
- State machines and the rest of the Rust-specific patterns: [rust-deep-dives.md](rust-deep-dives.md).

## Parse at the boundary: checklist

- Where does untrusted data enter (HTTP body, env, file, queue message, third-party response)? Each entry point has one parse step that returns a typed value or a typed error.
- The typed value has no public way to construct an invalid instance (private field, unexported field, schema-derived type).
- Serialisation round-trips through the same constructor (`UnmarshalJSON`, `try_from`, schema parse), so JSON cannot smuggle an invalid value in.
- Code behind the boundary contains no re-validation of the same invariant.

## Pitfalls

- Branding everything: wrappers for values that never leave one function add noise without safety.
- A branded type created by a plain cast (`as UserId`, `UserID(s)`) in many places: the brand then proves nothing. Funnel creation through one parse function.
- `if/elif` or `switch` without the exhaustiveness guard on a tagged type.
- Adding a conversion trait or implicit coercion between unit or ID types "for ergonomics".
- Defensive null checks and try/except around values the types already prove.
