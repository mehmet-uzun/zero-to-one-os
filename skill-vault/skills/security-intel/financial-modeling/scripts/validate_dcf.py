#!/usr/bin/env python3
"""validate_dcf.py -- structural and logic checks for a DCF workbook (.xlsx).

Checks, in order:
  1. Sheet structure: a 'DCF' sheet and a 'WACC' sheet are expected (the
     sensitivity tables live at the bottom of the DCF sheet; a separate
     'Sensitivity' sheet is accepted but not required).
  2. Recalculation state: if the workbook contains formulas but no cached
     values, it was never recalculated (openpyxl writes formulas without
     results). That is an ERROR: every later value check would be blind.
  3. Excel error values anywhere (#REF!, #DIV/0!, #VALUE!, #NAME?, #NULL!,
     #NUM!, #N/A).
  4. Terminal growth must be below WACC (ERROR otherwise). EVERY terminal
     growth label on the DCF sheet is checked (one per Bear/Base/Bull block),
     each against the nearest WACC label on the DCF sheet within 12 rows (its
     own scenario block), falling back to the WACC sheet's result.
  5. WACC within a 5-20% band (WARN outside; state the derivation).
  6. PV of terminal value as a share of enterprise value: WARN above 75% or
     below 40% (typical 50-70%).

Labels are located by text search in column cells, skipping sensitivity-table
headers (labels containing 'vs', 'sensitivity' or a backslash), so a WACC axis
header is never mistaken for the WACC input. Single-value checks (WACC, PV of
terminal value, enterprise value) take the FIRST match from the top of the
sheet. The value is the first numeric cell within four columns to the right of
the label.

Usage:
    python3 validate_dcf.py model.xlsx
    python3 validate_dcf.py model.xlsx --out results.json
Exit code: 0 PASS (warnings allowed), 1 FAIL, 2 unusable input.

Requires: openpyxl (pip install openpyxl). Run the xlsx skill's recalc script
first so cached values exist.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

EXCEL_ERRORS = ("#VALUE!", "#DIV/0!", "#REF!", "#NAME?", "#NULL!", "#NUM!", "#N/A")
SKIP_LABEL_TOKENS = (" vs", "vs.", "sensitivity", "\\")


class DCFModelValidator:
    """Validate one DCF workbook; results collected in errors / warnings / info."""

    def __init__(self, excel_path: str) -> None:
        try:
            import openpyxl  # noqa: F401
        except ImportError as exc:  # pragma: no cover - dependency message
            raise ImportError("openpyxl is not installed: pip install openpyxl") from exc
        import openpyxl

        if not Path(excel_path).exists():
            raise FileNotFoundError("file not found: %s" % excel_path)
        self.excel_path = excel_path
        self.wb_formulas = openpyxl.load_workbook(excel_path, data_only=False)
        self.wb_values = openpyxl.load_workbook(excel_path, data_only=True)
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.info: List[str] = []
        self.recalculated = True

    # ------------------------------------------------------------------ #
    def validate_all(self) -> Dict[str, Any]:
        self.check_sheet_structure()
        self.check_recalculated()
        self.check_formula_errors()
        if self.recalculated:
            self.check_dcf_logic()
        else:
            self.warnings.append("Logic checks skipped: no cached values to read.")
        return {
            "file": self.excel_path,
            "validation_date": datetime.now().isoformat(timespec="seconds"),
            "status": "PASS" if not self.errors else "FAIL",
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": self.errors,
            "warnings": self.warnings,
            "info": self.info,
        }

    # ------------------------------------------------------------------ #
    def check_sheet_structure(self) -> None:
        names = self.wb_values.sheetnames
        for sheet in ("DCF", "WACC"):
            if sheet in names:
                self.info.append("Found sheet: %s" % sheet)
            else:
                self.warnings.append("Expected sheet missing: %s" % sheet)

    def check_recalculated(self) -> None:
        formulas = 0
        cached = 0
        for name in self.wb_formulas.sheetnames:
            ws_f = self.wb_formulas[name]
            ws_v = self.wb_values[name]
            for row in ws_f.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and cell.value.startswith("="):
                        formulas += 1
                        if ws_v[cell.coordinate].value is not None:
                            cached += 1
        self.info.append("Total formulas: %d (with cached values: %d)" % (formulas, cached))
        if formulas and cached == 0:
            self.recalculated = False
            self.errors.append(
                "Workbook has %d formulas but no cached values: it was never recalculated. "
                "Run the xlsx skill's recalc script, then validate again." % formulas)
        elif formulas and cached < formulas:
            self.warnings.append(
                "%d of %d formulas have no cached value (blank results or partial recalculation)."
                % (formulas - cached, formulas))

    def check_formula_errors(self) -> None:
        total = 0
        for name in self.wb_values.sheetnames:
            for row in self.wb_values[name].iter_rows():
                for cell in row:
                    if isinstance(cell.value, str):
                        for err in EXCEL_ERRORS:
                            if err in cell.value:
                                self.errors.append("%s at %s!%s" % (err, name, cell.coordinate))
                                total += 1
                                break
        if total == 0:
            self.info.append("No Excel error values found")

    # ------------------------------------------------------------------ #
    def _find_value(self, sheet: str, must: Tuple[str, ...], any_of: Tuple[str, ...] = (),
                    lo: float = float("-inf"), hi: float = float("inf"),
                    max_row: int = 400, max_col: int = 30) -> Optional[Tuple[float, str]]:
        hits = self._find_all(sheet, must, any_of, lo, hi, max_row, max_col, first_only=True)
        return (hits[0][0], hits[0][1]) if hits else None

    def _find_all(self, sheet: str, must: Tuple[str, ...], any_of: Tuple[str, ...] = (),
                  lo: float = float("-inf"), hi: float = float("inf"),
                  max_row: int = 400, max_col: int = 30,
                  first_only: bool = False) -> List[Tuple[float, str, int]]:
        """All (value, coordinate, row) hits for a label, top to bottom."""
        hits: List[Tuple[float, str, int]] = []
        if sheet not in self.wb_values.sheetnames:
            return hits
        ws = self.wb_values[sheet]
        for row in ws.iter_rows(max_row=max_row, max_col=max_col):
            for cell in row:
                if not isinstance(cell.value, str):
                    continue
                text = cell.value.strip().lower()
                if any(tok in text for tok in SKIP_LABEL_TOKENS):
                    continue
                if not all(tok in text for tok in must):
                    continue
                if any_of and not any(tok in text for tok in any_of):
                    continue
                for offset in range(1, 5):
                    val = ws.cell(cell.row, cell.column + offset).value
                    if isinstance(val, bool):
                        continue
                    if isinstance(val, (int, float)) and lo < val < hi:
                        coord = ws.cell(cell.row, cell.column + offset).coordinate
                        hits.append((float(val), "%s!%s" % (sheet, coord), cell.row))
                        if first_only:
                            return hits
                        break
        return hits

    def _wacc(self) -> Optional[Tuple[float, str]]:
        for sheet in ("WACC", "DCF"):
            hit = self._find_value(sheet, ("weighted average cost of capital",), lo=0, hi=1)
            if hit:
                return hit
            hit = self._find_value(sheet, ("wacc",), lo=0, hi=1)
            if hit:
                return hit
        return None

    def check_dcf_logic(self) -> None:
        wacc = self._wacc()
        growths = self._find_all("DCF", ("terminal", "growth"), lo=-0.5, hi=1)
        dcf_waccs = self._find_all("DCF", ("wacc",), lo=0, hi=1)
        if growths and (wacc or dcf_waccs):
            for g_val, g_at, g_row in growths:
                near = [w for w in dcf_waccs if abs(w[2] - g_row) <= 12]
                if near:
                    w_val, w_at, _ = min(near, key=lambda w: abs(w[2] - g_row))
                elif wacc:
                    w_val, w_at = wacc
                else:
                    continue
                if g_val >= w_val:
                    self.errors.append("Terminal growth %.2f%% (%s) >= WACC %.2f%% (%s): the Gordon terminal "
                                       "value is infinite or negative." % (g_val * 100, g_at, w_val * 100, w_at))
                else:
                    self.info.append("Terminal growth %.2f%% (%s) < WACC %.2f%% (%s)"
                                     % (g_val * 100, g_at, w_val * 100, w_at))
        else:
            self.warnings.append("Could not locate both terminal growth and WACC labels.")

        if wacc:
            if not 0.05 <= wacc[0] <= 0.20:
                self.warnings.append("WACC %.2f%% (%s) is outside 5-20%%: document the risk-free rate, "
                                     "its date, ERP, beta and weights." % (wacc[0] * 100, wacc[1]))
            else:
                self.info.append("WACC %.2f%% within 5-20%%" % (wacc[0] * 100))

        pv_tv = (self._find_value("DCF", ("terminal", "value"), any_of=("pv", "present value"), lo=0)
                 or None)
        ev = self._find_value("DCF", ("enterprise", "value"), lo=0)
        if pv_tv and ev and ev[0] > 0:
            share = pv_tv[0] / ev[0]
            if share > 0.75:
                self.warnings.append("PV of terminal value is %.1f%% of EV (typical 50-70%%): the answer "
                                     "rests on perpetuity assumptions." % (share * 100))
            elif share < 0.40:
                self.warnings.append("PV of terminal value is %.1f%% of EV (typical 50-70%%): check whether "
                                     "terminal assumptions are too conservative or the forecast is too long."
                                     % (share * 100))
            else:
                self.info.append("PV of terminal value is %.1f%% of EV" % (share * 100))
        else:
            self.warnings.append("Could not locate PV of terminal value and enterprise value labels.")


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="validate_dcf.py",
                                 description="Validate a DCF workbook: structure, recalculation, "
                                             "error values, terminal growth < WACC, WACC band, TV share.")
    ap.add_argument("workbook", help="path to the .xlsx DCF model")
    ap.add_argument("--out", help="also write the JSON result to this path")
    args = ap.parse_args(argv)
    try:
        result = DCFModelValidator(args.workbook).validate_all()
    except (FileNotFoundError, ImportError, OSError) as exc:
        print(json.dumps({"file": args.workbook, "status": "ERROR", "error": str(exc)}, indent=2))
        return 2
    except Exception as exc:  # corrupt or non-xlsx file
        print(json.dumps({"file": args.workbook, "status": "ERROR",
                          "error": "cannot read workbook: %s" % exc}, indent=2))
        return 2
    print(json.dumps(result, indent=2))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
