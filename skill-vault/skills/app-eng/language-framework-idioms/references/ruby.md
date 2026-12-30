# Ruby and Rails

Assumes Ruby 3.2 or later and Rails 7.1 or 8.x. Read `.ruby-version` and the `rails` entry in `Gemfile.lock` first.

## Detect

- `Gemfile` / `Gemfile.lock`: Rails version, test framework (`rspec-rails` or minitest), job backend (Solid Queue, Sidekiq, GoodJob), linters (`rubocop`, `rubocop-rails`, `standard`), `brakeman`, `bundler-audit`.
- `config/application.rb` (`config.load_defaults`), `config/database.yml`, `.rubocop.yml`.

## Ruby idioms

- Keyword arguments for anything with more than two parameters or any boolean flag.
- `Data.define` (3.2+) for small immutable value objects; `Struct.new(..., keyword_init: true)` on older Ruby.
- Guard clauses and early returns; safe navigation (`user&.email`) only where nil is a legitimate value.
- `Enumerable` methods (`map`, `select`, `each_with_object`, `sum`) over manual accumulation; `case ... in` pattern matching for structured data.
- `# frozen_string_literal: true` where the project uses it.
- No monkey-patching of core classes in application code; refinements if truly needed.

## Rails structure

```
app/
  models/       persistence and domain logic close to the data
  controllers/  thin HTTP orchestration
  services/     multi-step business operations (Invoices::Create)
  forms/        form objects spanning several models
  queries/      reusable, composable queries
  jobs/         background work
  policies/     authorisation (when using Pundit)
  components/   ViewComponent classes for view logic that needs tests
```

Avoid `app/utils`, `app/managers`, `app/lib`; if code does not fit, rethink the design; truly generic code goes in `lib/`.

## Rails patterns

**Service objects**: namespaced by domain, `.call` delegating to `#call`, returning a result object, writes in a transaction, side effects after the write.

```ruby
module Invoices
  class Create
    Result = Data.define(:success, :invoice, :errors) do
      def success?
        success
      end
    end

    def self.call(**kwargs)
      new(**kwargs).call
    end

    def initialize(params:, user:)
      @params = params
      @user = user
    end

    def call
      invoice = build_invoice
      ApplicationRecord.transaction { invoice.save! }
      enqueue_follow_ups(invoice)          # after the transaction commits
      Result.new(success: true, invoice: invoice, errors: nil)
    rescue ActiveRecord::RecordInvalid => e
      Result.new(success: false, invoice: e.record, errors: e.record.errors)
    end

    private

    attr_reader :params, :user

    def build_invoice
      user.invoices.new(params)   # plus line items and totals
    end

    def enqueue_follow_ups(invoice)
      InvoiceMailer.created(invoice).deliver_later
    end
  end
end
```

**Query objects** accept a scope so they compose:

```ruby
module Invoices
  class Overdue
    def self.call(scope: Invoice.all, as_of: Time.current)
      scope.where(status: :sent).where(due_date: ..as_of).includes(:customer, :line_items)
    end
  end
end
# Invoices::Overdue.call(scope: current_user.invoices)
```

A scope that grows past three chained conditions or takes parameters wants to be a query object.

**Form objects** (`ActiveModel::Model` plus `ActiveModel::Attributes`) for forms that span models; validate, then create records inside one transaction and merge record errors back.

**Active Record**

- Eager-load by default (`includes`; `preload` for separate queries, `eager_load` when filtering on the association); `strict_loading` to raise on accidental lazy loads.
- `counter_cache: true` instead of repeated `COUNT(*)`; existing rows need a backfill.
- Callbacks only for normalisation (`before_validation :normalize_email`); side effects (mail, jobs, cache) belong in services.
- Concerns only for behaviour shared by at least two unrelated models.
- No `default_scope` on important models; prefer an explicit named scope.
- Status-like tables (`OrderStatus`) are usually enums, not models.

## Concurrency and jobs

- Puma runs threads: no class-level mutable state; the database pool size covers the thread count.
- Jobs receive IDs, not records; `perform` is idempotent; `retry_on` for transient errors and `discard_on` for permanent ones, set explicitly.
- Idempotency for external calls: a record with a unique `idempotency_key` index (`create_or_find_by!`) plus the same key sent to the remote API, so a crash between the remote call and the local update still yields one effect.
- Solid Queue (Rails 8 default) fits modest throughput; Sidekiq when high throughput, mature tooling or existing Redis matter.

## Errors

- Rescue specific exceptions; `save!` inside transactions and rescue `ActiveRecord::RecordInvalid` at the service boundary.
- Return result objects to controllers; controllers branch on `success?` and render with the proper status (`:unprocessable_entity`).
- Side-effect failures (notifications) are logged without rolling back the primary write, when that is the business rule.

## Testing

- RSpec or minitest as the project uses; request specs for HTTP behaviour; service objects tested directly; factories (factory_bot) with minimal valid data.
- Test failure results, authorisation and N+1 regressions (`strict_loading` in tests helps).

## Anti-patterns

| Anti-pattern | Fix |
|---|---|
| Controller action over about ten lines, controller over about 80 | Service objects, more controllers |
| Model with 30+ methods orchestrating others | Services |
| `after_save` chains with side effects | Explicit calls in a service |
| `accepts_nested_attributes_for` with conditional logic | Form object |
| `default_scope` hiding rows | Named scope |
| Records passed to jobs | IDs |
| Non-idempotent job calling an external API | Idempotency key plus unique index |

## Closing chain

```bash
bundle exec rubocop
bundle exec rspec                      # or: bin/rails test
bin/rails zeitwerk:check               # autoload and naming
bin/rails db:migrate:status            # nothing pending on the dev database
bundle exec brakeman -q                # when brakeman is in the Gemfile
bundle exec bundler-audit check        # when present
```
