# n8n expressions

All dynamic content in node parameter fields uses double braces: `{{ expression }}`. Stored in workflow JSON, a field that holds an expression starts with `=` (`"text": "=Hello {{$json.body.name}}"`); without the leading `=` it is literal text.

## Core variables

| Variable | Meaning |
|---|---|
| `$json` | current item JSON from the immediate predecessor only |
| `$('Node Name').item.json.x` | the paired item of another node (current style) |
| `$node["Node Name"].json.x` | older equivalent; node names in quotes, case-sensitive, exact |
| `$input.first()`, `$input.all()`, `$input.item` | items of the current node's input |
| `$now`, `$today` | Luxon date-times: `$now.toFormat('yyyy-MM-dd')`, `$now.plus({days: 7})` |
| `$env.NAME` | environment variable (may be blocked on your instance) |
| `$itemIndex`, `$runIndex`, `$execution.id`, `$workflow.name` | execution context |
| `$vars`, `$secrets`, `$binary` | instance variables, external secrets, binary data of the current item |

Webhook node output: `{headers, params, query, body}`. User data is under `body`.

## Syntax rules

1. Wrap in `{{ }}`: `{{$json.email}}`. Without braces it is literal text.
2. Names with spaces use brackets: `{{$json['first name']}}`, `{{$node["HTTP Request"].json.data}}`.
3. Arrays use brackets: `{{$json.items[0].name}}`, not `.items.0.name`. Last item: `{{$json.items[$json.items.length - 1].name}}`.
4. Node references need `.json`: `$node["Webhook"].json.body.email`.
5. No nested braces: `{{$json.field}}`, not `{{{$json.field}}}`.
6. Text and expressions concatenate: `Hello {{$json.body.name}}!`. No template literals or `+` in field expressions.
7. The `=` prefix belongs only to JSON storage or whole-field expressions; in a plain text field it appears as literal text if typed.
8. Static fields: webhook paths cannot hold expressions (use `:param` URL parameters). Credentials are not set by expressions: use the credential system.
9. Not for Code nodes: there you write plain JavaScript or Python (see the Code node references).

## Useful expression forms

```
{{$json.status === 'active' ? 'Active' : 'Inactive'}}      ternary
{{$json.email || 'no-email'}}   {{$json.n ?? 0}}            defaults
{{$json.email.toLowerCase().trim()}}                        string methods
{{$json.users.map(u => u.email).join(', ')}}                arrays
{{$json.price * 1.1}}                                       math
{{$now.minus({hours: 24}).toISO()}}                         dates
{{ $("Source").all().map(i => ({ option: i.json.name })) }} other node, all items
```

## Fix table

| Symptom | Cause | Fix |
|---|---|---|
| literal `$json.x` shown | no braces (or no `=` in JSON) | add `{{ }}` and `=` |
| webhook field undefined | data under body | `$json.body.x` |
| syntax error with spaces | dot notation | brackets and quotes |
| `Cannot read property 'Request' of undefined` | unquoted node name | `$node["HTTP Request"]` |
| undefined though node ran | wrong case or missing `.json` | exact name, add `.json` |
| `{{value}}` shown | double wrapping | single braces |
| `Cannot read property 'X' of undefined` | parent missing | check the path, optional chaining `?.` |
| `X is not a function` | wrong type | check the value type in the preview |
| literal `=` in output | `=` typed in a text field | remove it |

## Empty resolved values

An expression that resolves silently to null, undefined or an empty string is the commonest cause of a "successful but empty" field. Check the live preview in the expression editor (the fx field), then the node's real input items. Variables from `$vars`, `$secrets` or the environment are not stored in execution data, so they look empty when replayed.

## Examples

Webhook to chat message: `New form submission: {{$json.body.name}} <{{$json.body.email}}>`.
HTTP result in an email: `Product: {{$node["HTTP Request"].json.data.items[0].name}}`.
Order confirmation: URL `https://api.example.com/orders/{{$json.body.order_id}}`, subject `Order {{$node["Webhook"].json.body.order_id}} confirmed`, body line `Items: {{$node["HTTP Request"].json.order.items.join(', ')}}`.
Date examples: `yyyy-MM-dd`, `HH:mm:ss`, `MMMM dd, yyyy`.

## Database values

Do not splice expressions into SQL text. Use the node's query parameters so values are bound, not concatenated (see the database pattern).
