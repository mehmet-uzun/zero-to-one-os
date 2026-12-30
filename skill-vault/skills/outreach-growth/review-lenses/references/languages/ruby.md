# Ruby review notes

Load with `universal.md`. Only Ruby and Rails specifics are here.

## Before reviewing

Use the project's checks (RuboCop, the test suite, a security scanner if the project runs one).

## Risk signals

- `puts`, `p`, `pp`, `binding.pry`, `byebug`, `debugger` left in.
- `# rubocop:disable` without a reason; hardcoded `SECRET_KEY_BASE` or tokens.

## Security

- `eval`, `instance_eval`, `class_eval`, `send` / `public_send` with user-controlled strings.
- `system`, `exec`, backticks with user input.
- `YAML.load` on untrusted data (`YAML.safe_load`); `Marshal.load` on untrusted data.
- SQL string interpolation in ActiveRecord: `where("name = ?", name)` or hash conditions.
- `redirect_to params[...]` without validation (open redirect).
- `render inline:` with user data; `html_safe` / `raw` on user input.
- Controllers without strong parameters (mass assignment).

## Errors

- `rescue Exception`: catches signals and exits; use `StandardError` or a specific class.
- Empty `rescue`; `rescue` for control flow (rescuing `RecordNotFound` instead of `find_by`).
- `raise e` instead of bare `raise` inside `rescue` (loses the backtrace).
- `ensure` blocks that can raise and mask the original error.

## Concurrency and jobs

- Shared mutable state between threads without a `Mutex`; `@@class_variables` mutated in threaded servers.
- `Thread.new` without keeping the reference (exceptions disappear).
- Background jobs that are not idempotent (they are retried).

## Resources and performance

- `File.open` without the block form.
- N+1 queries: `includes`, `preload`, `eager_load`; `.count` on relations inside loops or views.
- `require` inside method bodies; `Hash#merge` in a loop (`merge!` or `each_with_object`).

## Idioms

- `method_missing` without `respond_to_missing?`.
- `map` / `select` / `filter_map` / `each_with_object` instead of `each` with an accumulator.
- `find_by` over `where(...).first`.
- Frozen string constants; pattern matching (`case/in`) for complex destructuring; `Data.define` for simple value objects.
- Rails: thin controllers (logic in models, service objects or concerns); authorization in `before_action`, not inline; side-effectful `after_commit` callbacks that belong in a service.
