# Export: block registry sidecar (`--registry`)

Emit a machine-readable `<basename>.registry.json` of a diagram's `data-block-*` metadata. **Manual only, and only on `--registry`.**

Applies to diagrams drawn with the editorial-diagrams *traceable block decomposition* pattern: tree nodes carrying `data-block-id`, `data-block-parent`, `data-block-name` and terse `data-block-input`, `-output`, `-constraint`, `-assumption`, `-impl` values. Any other diagram, including a plain tree without the pattern, has no blocks.

The registry is a **projection, not a second source of truth.** Every value traces to an attribute literally present in the HTML. Nothing is inferred, summarized or supplemented from diagram text, node position or judgment. Rasterization is a separate procedure ([export.md](export.md)); `--registry` alone never needs a browser.

## Command

```bash
python3 <skill>/scripts/export_registry.py diagram.html [out.registry.json]
python3 <skill>/scripts/export_registry.py diagram.html --check
```

## JSON schema

```json
{
  "source": "payments-blocks.html",
  "blocks": [
    {
      "id": "PAY-001",
      "name": "Payment Gateway",
      "output": "Settled transaction record",
      "constraint": "Every transaction reaches exactly one terminal state",
      "impl": "src/payments/gateway/"
    },
    {
      "id": "PAY-001-01",
      "parent": "PAY-001",
      "name": "Card Authorization",
      "input": "Raw card details from checkout",
      "output": "Authorization token or decline",
      "constraint": "Never persists a raw card number",
      "assumption": "Runs behind the PCI-scoped boundary",
      "impl": "src/payments/authorization/"
    }
  ]
}
```

- `source`: basename of the HTML file.
- `blocks`: one entry per element carrying `data-block-id`, in **document order**, never re-sorted by parent. A tree authored row by row exports row by row.
- `id`, `name`: required by the pattern. `parent`: only for non-root blocks; omitted, never `null`, for a root.
- `input`, `output`, `constraint`, `assumption`, `impl`: only when the attribute exists on that node; the key is omitted rather than written empty.
- No other keys and **no timestamp**: the file is regenerated on demand and diffed in version control, so two runs over identical source must produce identical bytes.

## Procedure (what the script does)

1. Read the source HTML; refuse a gallery or multi-diagram page.
2. Find every element with `data-block-id`; skip other nodes silently, including in a diagram that mixes pattern and non-pattern nodes.
3. Read `data-block-id`, `-parent`, `-name`, `-input`, `-output`, `-constraint`, `-assumption`, `-impl` where present; `data-block-name` maps to `name`, the rest drop the prefix.
4. Keep values verbatim: only surrounding whitespace is trimmed; no case change, no path reformatting.
5. Write `<basename>.registry.json` next to the source, or the explicit output path.

## Edge cases

| Situation | Do |
|---|---|
| No `data-block-id` anywhere | Refuse and say the diagram does not use the pattern. Never write an empty `{"blocks": []}`. |
| Duplicate IDs | Emit every entry in document order; do not deduplicate. |
| Parent missing from the file, or a parent cycle | Emit exactly as authored. Export mirrors the source. |
| Gallery or multi-diagram page | Refuse; ask for the specific diagram file. |
| `--registry` with `--format=svg/png` | Independent outputs: registry JSON plus the requested image. `--scale` does not affect the registry. |

## Structural check (separate, explicit step)

`--check` reports duplicate IDs, blocks without a name, parents that do not resolve and parent cycles, writes nothing, and exits 1 when it finds a problem. Run it only when asked or before handing the registry to a traceability tool; export never implies it and never repairs the data.

## Never

- Validate or fix IDs, parents or cycles during export.
- Correlate a block's metadata with its drawn position or connectors.
- Write a timestamp, tool version or any field not literally sourced from a `data-block-*` attribute.
- Modify the source HTML or emit a registry without `--registry`.
