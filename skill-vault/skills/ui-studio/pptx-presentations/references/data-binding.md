# Binding deck numbers to a workbook

When every figure in a deck must trace to a model, read values programmatically instead of retyping them.

1. Recalculate the workbook first (`python scripts/recalc.py model.xlsx` in `xlsx-spreadsheets`); openpyxl only sees cached values.
2. Resolve named ranges:
   ```python
   from openpyxl import load_workbook
   wb = load_workbook("model.xlsx", data_only=True)
   def nr(name):
       sheet, coord = next(wb.defined_names[name].destinations)
       return wb[sheet][coord].value
   implied = nr("ImpliedSharePriceBase")
   slide.shapes.title.text = f"Implied share price of ${implied:.2f} (base case)"
   ```
3. Footnote every figure with its origin in the form `file, Sheet!Cell` (for example `Source: model.xlsx, Inputs!C3`).
4. Charts: when styling must match the model exactly, render the chart from the workbook to PNG and embed it; otherwise keep native charts with `addChart`.
5. One idea per slide; the title states the takeaway ("Revenue growth accelerated to 14% in Q3"), not the topic.
6. This only writes a file. Delivery (email, upload) is a separate, approved step.
