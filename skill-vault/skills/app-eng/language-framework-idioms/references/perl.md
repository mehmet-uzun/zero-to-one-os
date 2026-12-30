# Perl

Assumes Perl 5.36 or later; notes mark 5.38 and 5.40 features. Check the `use v5.xx` lines and the perl version required by `cpanfile` or `Makefile.PL` first; legacy code may need the old idioms.

## Detect

- `cpanfile` (and `cpanfile.snapshot` with Carton), `Makefile.PL` / `Build.PL` / `dist.ini`, `lib/`, `bin/`, `t/`.
- `.perltidyrc`, `.perlcriticrc`; OO style in use (Moo, Moose, native `class`, blessed hashes); web framework (Mojolicious, Dancer2, Catalyst) if any.

## Idioms

- `use v5.36;` enables `strict`, `warnings`, `say` and subroutine signatures in one line.

  ```perl
  use v5.36;

  sub connect_db($host, $port = 5432, $timeout = 30) {
      return DBI->connect("dbi:Pg:host=$host;port=$port", undef, undef,
          { RaiseError => 1, PrintError => 0, AutoCommit => 1 });
  }
  ```

- Know context: an array in scalar context is its length; force it with `scalar`.
- Postfix dereferencing (`$data->{users}->@*`, `$h->%*`, slices `->@[0, 1]`).
- `isa` infix operator (5.32+): `if ($obj isa 'My::Class') { ... }`.
- Moo with `Types::Standard` for objects (`has name => (is => 'ro', isa => Str, required => 1)`); Moo roles with `requires`; Moose only when its meta-object protocol is needed. Native `class` / `field` / `method` exists from 5.38 but is experimental.
- Regexes: named captures with `/x` and comments; precompile with `qr//`; `$+{name}` instead of `$1`.
- Files: three-argument `open` with an encoding layer and `autodie`, or `Path::Tiny`.

  ```perl
  use autodie;
  open my $fh, '<:encoding(UTF-8)', $path;
  ```

- Modules export nothing by default: `use Exporter 'import'; our @EXPORT_OK = qw(trim);`.
- Constants with `use constant`; configuration as object attributes, not mutable package globals.

| Legacy | Modern |
|---|---|
| `use strict; use warnings;` | `use v5.36;` |
| `my ($x, $y) = @_;` | `sub f($x, $y) { ... }` |
| `@{ $ref }`, `%{ $ref }` | `$ref->@*`, `$ref->%*` |
| `open FH, "< $file"` | `open my $fh, '<:encoding(UTF-8)', $file` |
| Blessed hashref with hand-written accessors | Moo class with types |
| `$1`, `$2` | `$+{name}` |
| `eval { }; if ($@)` | Try::Tiny or native `try`/`catch` (5.40) |
| `blessed($o) && $o->isa('X')` | `$o isa 'X'` |

## Concurrency

- Interpreter threads (`threads`) are discouraged; use processes (`fork`, Parallel::ForkManager) for CPU parallelism and an event loop (Mojo::IOLoop, IO::Async, AnyEvent, whichever the project uses) for concurrent I/O.
- Do not share database handles across `fork`; reconnect in the child.

## Errors

- `die` with an exception object or a message ending in `\n` (no line number) for user-facing errors.
- Plain `eval` loses errors when `$@` is clobbered by a destructor; use the "returns true" form or a library:

  ```perl
  my $ok = eval { risky(); 1 };
  if (!$ok) { my $err = $@ || 'unknown error'; ... }
  ```

- `Try::Tiny` on older perls (the error is in `$_` inside `catch`); native `try`/`catch ($e)` is stable from 5.40.
- DBI with `RaiseError => 1` and placeholders (`$dbh->do('UPDATE t SET a = ? WHERE id = ?', undef, $a, $id)`); never interpolate values into SQL.

## Security

- Never two-argument `open` or user data in the mode string.
- Never `eval "require $module"`; load modules dynamically with `Module::Runtime::require_module($module)` after validating the name.
- Never `no strict 'refs'` to build variable names; use a hash.
- Taint mode (`-T`) for scripts that handle untrusted input in privileged contexts.

## Testing

- `Test2::V0` (or `Test::More`), files under `t/` with a `00-load.t` compile test; `Test::MockModule` for seams.
- Run with `prove -lr t`; Carton projects with `carton exec -- prove -lr t`.

## Anti-patterns

```perl
open FH, $filename;                 # two-argument open: injection risk
my $obj = new Foo(bar => 1);        # indirect object syntax; write Foo->new(bar => 1)
no strict 'refs';                   # symbol-table tricks; use a hash
our $TIMEOUT = 30;                  # mutable global config; use constant or an attribute
eval "use $module";                 # code injection; use Module::Runtime
map { process($_) } grep { validate($_) } @items;   # dense chains on $_; name the steps
```

## Closing chain

```bash
for f in bin/*; do perl -Ilib -c "$f"; done  # syntax check for scripts
perlcritic lib bin                           # with .perlcriticrc when present
perltidy --profile=.perltidyrc -st "$FILE" | diff -u "$FILE" -   # formatting check per changed file, when perltidy is used
prove -lr t                                  # or: carton exec -- prove -lr t
```
