# Docstrings and code comments

A comment states the contract or the rationale the code cannot express. It does not restate what the code already says. Write enough to preserve the contract, then remove narration, repetition and decoration.

## Required coverage by location

Add or restore prose where code, types and structure do not communicate the following. Do not add a comment where these facts are already obvious locally.

| Location | Must cover | Delete |
|---|---|---|
| Public API doc comment | purpose; caller-visible return distinctions; errors, throws or rejections and when; side effects; ownership of returned or passed objects; timing, cancellation and durability guarantees | restated signatures |
| Internal comment | non-local invariants, race and ordering constraints, ownership, security boundaries, surprising failure behavior | control-flow narration, code restatement |
| Module or file header | the module's role, dependencies, responsibilities, non-obvious architecture choices (link the rationale) | file inventories |
| Test | only non-obvious design: why this fixture, assertion, platform accommodation or indirect observation is needed | walkthroughs of what the test does |
| Config or example comment | access limits, non-obvious wiring or load order, security stance, likely misuse | narration of entries the config already shows |
| Error and diagnostic message | the failing subject or path, the violated rule, the correction when not obvious | internal execution narration |

## Every exported function

Verify each item by reading the implementation, not the name:

- Purpose in one sentence.
- Parameters: type, meaning, default, constraints.
- Return value and its distinct cases.
- Errors and the conditions that raise them.
- Edge cases: behavior with null or missing input, empty collections, boundary values (zero, maximum, negative).
- One usage example of the most common call.

Do not document private or internal functions unless they are complex and critical. Do not document obvious getters, setters or thin wrappers. A function too complex to document clearly is a refactor signal: report it instead of covering it with prose.

## Trimming without losing meaning

Before shortening a comment, list every proposition in it and keep each relevant one:

- actor and action
- condition, timing and ordering
- modality (must, may, never)
- negative guarantees and exceptions
- ownership, side effects, failure modes and consequences

A smaller word count alone is not an improvement. Keep the complete local contract at the point of use; link to the owning document for architecture, algorithms, history and long examples. Keep non-obvious rationale when omitting it could plausibly lead someone to misuse or "simplify" the code incorrectly.

## Formats by language

| Language | Format | Convention |
|---|---|---|
| Python | docstrings, sectioned (`Args:`, `Returns:`, `Raises:`, `Example:`) or the project's existing style | PEP 257 |
| TypeScript, JavaScript | TSDoc or JSDoc (`@param`, `@returns`, `@throws`, `@example`) | TypeDoc |
| Go | doc comment starting with the identifier's name | godoc |
| Rust | `///` comments with `# Examples` that compile as doctests | rustdoc |
| Java | Javadoc (`@param`, `@return`, `@throws`) | Javadoc |
| C#, .NET | XML doc comments (`<summary>`, `<param>`, `<returns>`, `<exception>`) | XML doc |
| C, C++ | Doxygen (`@brief`, `@param`, `@return`) | Doxygen |

Match the style already used in the project, even when another style is more common.

## Examples

Python:
```python
def load_rows(path: str, *, validate: bool = True) -> list[dict]:
    """Read a CSV file into a list of row dicts.

    Args:
        path: Path to a UTF-8 CSV file with a header row.
        validate: When true, rows with missing required columns raise instead of being skipped.

    Returns:
        One dict per data row, keyed by header. An empty file returns an empty list.

    Raises:
        FileNotFoundError: path does not exist.
        ValueError: validate is true and a row lacks a required column.
    """
```

TypeScript:
```typescript
/**
 * Fetch a user and shape it for display.
 *
 * @param userId - Unique user identifier.
 * @param options.cacheSeconds - Cache lifetime; `0` disables caching. Default `60`.
 * @returns The display model. Never `null`; a missing user throws.
 * @throws {NotFoundError} The user does not exist.
 * @throws {NetworkError} The API is unreachable after 3 retries.
 */
```

Go:
```go
// Parse reads the config at path and returns the merged settings.
// A missing file is not an error: Parse returns defaults.
// It returns an error when the file exists but is not valid YAML.
func Parse(path string) (*Settings, error) {
```

## Rules

- Comments say why, not what.
- Behavior, not implementation: describe what a function guarantees, not how it does it.
- Update existing doc comments instead of adding parallel ones.
- Generated API reference reads these comments: fix the comment, then regenerate the reference.
- To measure Python docstring coverage, `doc-sync` ships `docsync.py docstrings`.
