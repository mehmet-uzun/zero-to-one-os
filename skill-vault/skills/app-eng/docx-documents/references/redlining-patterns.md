# Tracked-change XML patterns

Use when editing `word/document.xml` directly. Always set `w:id` (unique), `w:author` and `w:date` on `w:ins`/`w:del`.

## Rules

- Replace the whole `<w:r>` with `<w:del>...</w:del><w:ins>...</w:ins>` as siblings; never inject tracked-change tags inside a run.
- Copy the original run's `<w:rPr>` into the tracked runs so bold, size and font survive.
- Inside `<w:del>` the text element is `<w:delText>`, and `<w:delInstrText>` replaces `<w:instrText>`.
- Mark only what changes. To turn "30 days" into "60 days":
  ```xml
  <w:r><w:t xml:space="preserve">The term is </w:t></w:r>
  <w:del w:id="1" w:author="Editor" w:date="2025-01-01T00:00:00Z"><w:r><w:delText>30</w:delText></w:r></w:del>
  <w:ins w:id="2" w:author="Editor" w:date="2025-01-01T00:00:00Z"><w:r><w:t>60</w:t></w:r></w:ins>
  <w:r><w:t xml:space="preserve"> days.</w:t></w:r>
  ```
- Add `xml:space="preserve"` to any `<w:t>` with leading or trailing spaces.
- Element order in `<w:pPr>`: `pStyle`, `numPr`, `spacing`, `ind`, `jc`, `rPr` last. Inside `rPr` the `<w:del/>` or `<w:ins/>` mark comes first.

## Delete a whole paragraph (or list item)

Also mark the paragraph mark as deleted, otherwise accepting leaves an empty paragraph or an empty bullet:
```xml
<w:p>
  <w:pPr>
    <w:numPr>...</w:numPr>
    <w:rPr><w:del w:id="3" w:author="Editor" w:date="2025-01-01T00:00:00Z"/></w:rPr>
  </w:pPr>
  <w:del w:id="4" w:author="Editor" w:date="2025-01-01T00:00:00Z">
    <w:r><w:delText>Entire paragraph being deleted.</w:delText></w:r>
  </w:del>
</w:p>
```

## Reject another author's insertion

Nest your deletion inside their insertion:
```xml
<w:ins w:id="5" w:author="Jane" w:date="...">
  <w:del w:id="10" w:author="Editor" w:date="..."><w:r><w:delText>their inserted text</w:delText></w:r></w:del>
</w:ins>
```

## Restore another author's deletion

Leave their `<w:del>` alone and add an insertion after it:
```xml
<w:del w:id="5" w:author="Jane" w:date="..."><w:r><w:delText>deleted text</w:delText></w:r></w:del>
<w:ins w:id="10" w:author="Editor" w:date="..."><w:r><w:t>deleted text</w:t></w:r></w:ins>
```

## Comment markers

`commentRangeStart` and `commentRangeEnd` are children of `<w:p>`, siblings of `<w:r>`, never inside a run. The reference run follows the range end:
```xml
<w:commentRangeStart w:id="0"/>
<w:r><w:t>commented text</w:t></w:r>
<w:commentRangeEnd w:id="0"/>
<w:r><w:rPr><w:rStyle w:val="CommentReference"/></w:rPr><w:commentReference w:id="0"/></w:r>
```
A reply nests its range markers inside the parent's range and has its own reference run.

## Checks

- `python scripts/office/validate.py out.docx --original in.docx --author "<name>"` reports any text changed without a `w:ins`/`w:del` around it.
- Accepting everything: `python scripts/accept_changes.py in.docx out.docx`. Deleted paragraph marks followed by an empty spacer paragraph can leave a stray empty paragraph; check the XML rather than trusting either view.
