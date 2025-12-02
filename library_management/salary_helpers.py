# apps/library_management/library_management/salary_helpers.py
import json
import traceback
import frappe
from frappe.utils import flt
import ast

# -------------------------
# Safety: evaluate simple arithmetic formulas only
# -------------------------
ALLOWED_AST_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Num,
    ast.Name,
    ast.Load,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Mod,
    ast.Pow,
    ast.USub,
    ast.UAdd,
    ast.Constant,  # py3.8+
    ast.Tuple,
    ast.List,
)

# Names we allow inside formulas (user can use 'base', and optionally working-days related names)
ALLOWED_NAMES = {"base", "payment_days", "total_working_days", "ratio"}


def _safe_eval_formula(expr, context):
    """
    Safely evaluate a simple arithmetic expression using limited names in context.
    context: dict of allowed names (e.g. {"base": 30000, "payment_days":30, ...})
    Returns float result or 0.0 on any error.
    """
    if not expr:
        return 0.0
    try:
        parsed = ast.parse(str(expr), mode="eval")
    except Exception:
        return 0.0

    for node in ast.walk(parsed):
        if not isinstance(node, ALLOWED_AST_NODES):
            return 0.0
        if isinstance(node, ast.Name):
            if node.id not in ALLOWED_NAMES:
                return 0.0
        if isinstance(node, ast.Call):
            # disallow calls explicitly
            return 0.0

    try:
        # restrict builtins and pass only allowed names
        safe_globals = {"__builtins__": None}
        safe_locals = {k: float(v or 0.0) for k, v in (context or {}).items() if k in ALLOWED_NAMES}
        val = eval(compile(parsed, "<string>", "eval"), safe_globals, safe_locals)
        return float(val or 0.0)
    except Exception:
        return 0.0


# -------------------------
# Helpers
# -------------------------


def _discover_actual_structure_table_fields_on_salary_slip():
    """
    Return (earnings_fieldname, deductions_fieldname) for Salary Slip that point to DocType 'Actual Structure'.
    Tries Salary Slip meta first, falls back to Custom Field records.
    """
    try:
        ss_meta = frappe.get_meta("Salary Slip")
    except Exception:
        ss_meta = None

    matches = []
    if ss_meta:
        table_fields = [f for f in ss_meta.fields if f.fieldtype == "Table" and getattr(f, "options", None)]
        matches = [f.fieldname for f in table_fields if (f.options or "").strip().lower() == "actual structure".lower()]

    if not matches:
        try:
            cfs = frappe.get_all(
                "Custom Field",
                filters={"dt": "Salary Slip", "options": "Actual Structure"},
                fields=["fieldname"],
                order_by="name asc",
            )
            matches = [c.get("fieldname") for c in cfs if c.get("fieldname")]
        except Exception:
            matches = []

    if not matches:
        return None, None

    if len(matches) == 1:
        return matches[0], None

    preferred_earn = None
    preferred_deduct = None
    for name in matches:
        ln = name.lower()
        if "earn" in ln and not preferred_earn:
            preferred_earn = name
        if ("deduct" in ln or "deduction" in ln) and not preferred_deduct:
            preferred_deduct = name

    return preferred_earn or matches[0], preferred_deduct or (matches[1] if len(matches) > 1 else None)


def _get_salary_structure_doc_for_employee(employee, salary_structure_name=None):
    """
    Return Salary Structure doc for the employee or given name (best-effort).
    """
    try:
        if salary_structure_name:
            return frappe.get_doc("Salary Structure", salary_structure_name)
    except Exception:
        pass

    try:
        if employee:
            # prefer assignment filter by is_active if available; if not, fallback below
            try:
                assign = frappe.get_all(
                    "Salary Structure Assignment",
                    filters={"employee": employee, "is_active": 1},
                    fields=["salary_structure"],
                    order_by="modified desc",
                    limit_page_length=1,
                )
                if assign:
                    return frappe.get_doc("Salary Structure", assign[0].salary_structure)
            except Exception:
                # ignore and fallback to a safer get_all without is_active
                pass

            # fallback: latest assignment for the employee (best-effort)
            try:
                assign2 = frappe.get_all(
                    "Salary Structure Assignment",
                    filters={"employee": employee},
                    fields=["salary_structure"],
                    order_by="modified desc",
                    limit_page_length=1,
                )
                if assign2:
                    return frappe.get_doc("Salary Structure", assign2[0].salary_structure)
            except Exception:
                pass

            ss_name = frappe.db.get_value("Employee", employee, "salary_structure")
            if ss_name:
                return frappe.get_doc("Salary Structure", ss_name)
    except Exception:
        pass

    return None


def _get_assignment_base_for_employee(employee):
    """
    Return the 'base' value from the active Salary Structure Assignment for the employee (if present).
    Tries is_active first (if column exists), otherwise falls back to latest assignment record.
    """
    try:
        # try safe get_value first
        try:
            row = frappe.db.get_value(
                "Salary Structure Assignment",
                {"employee": employee, "is_active": 1},
                ["base"],
                as_dict=True,
            )
            if row and row.get("base") is not None:
                return flt(row.get("base"))
        except Exception:
            # likely column 'is_active' missing; fallback to get_all
            pass

        # fallback: latest assignment by modified desc
        try:
            assigns = frappe.get_all(
                "Salary Structure Assignment",
                filters={"employee": employee},
                fields=["base", "salary_structure"],
                order_by="modified desc",
                limit_page_length=1,
            )
            if assigns and len(assigns) > 0:
                base_val = assigns[0].get("base") if isinstance(assigns[0], dict) else getattr(assigns[0], "base", None)
                if base_val is not None:
                    return flt(base_val)
        except Exception:
            pass
    except Exception:
        pass
    return 0.0


def _extract_component_amount_from_ss_row(row, assignment_base, doc_payment_days=None, doc_total_working_days=None):
    """
    Given a Salary Structure child row (object-like or dict-like) determine monthly amount.
    Priority:
      1) If row.amount is present and non-zero AND amount_based_on_formula is False => use it
      2) If amount_based_on_formula is True or formula exists => evaluate formula with context
         Context includes base (assignment_base), payment_days and total_working_days and ratio
      3) If default_amount available => use it
      4) else 0.0

    Returns (component_name, monthly_amount_float)
    """
    try:
        # read component fields from either dict-like or object-like row
        if hasattr(row, "get"):
            comp = row.get("salary_component") or row.get("component") or row.get("salary_component_name")
            amt_field = row.get("amount")
            formula = row.get("formula")
            amount_based_on_formula = bool(row.get("amount_based_on_formula"))
            default_amount = row.get("default_amount")
        else:
            comp = getattr(row, "salary_component", None) or getattr(row, "component", None)
            amt_field = getattr(row, "amount", None)
            formula = getattr(row, "formula", None)
            amount_based_on_formula = bool(getattr(row, "amount_based_on_formula", False))
            default_amount = getattr(row, "default_amount", None)

        # If explicit amount provided and non-zero and NOT amount_based_on_formula => use it
        try:
            if amt_field is not None and not amount_based_on_formula:
                val = float(amt_field)
                if val:
                    return comp, flt(val)
        except Exception:
            # ignore parsing errors and fall back to formula/default
            pass

        # Try formula if present (or if amount_based_on_formula explicitly set)
        if formula:
            try:
                # prepare context for evaluation
                payment_days = flt(doc_payment_days or 0)
                total_working_days = flt(doc_total_working_days or 0)
                ratio = (float(payment_days) / float(total_working_days)) if total_working_days else 1.0
                ratio = max(0.0, min(1.0, ratio))
                context = {
                    "base": float(assignment_base or 0.0),
                    "payment_days": payment_days,
                    "total_working_days": total_working_days,
                    "ratio": ratio,
                }
                monthly = _safe_eval_formula(str(formula), context)
                return comp, flt(monthly)
            except Exception:
                # fallback later
                pass

        # fallback to default_amount if provided
        try:
            if default_amount is not None:
                val = float(default_amount)
                if val:
                    return comp, flt(val)
        except Exception:
            pass

        # nothing available
        return comp, 0.0
    except Exception:
        return None, 0.0


# -------------------------
# Main populate: use formulas from Salary Structure children (Option A)
# -------------------------


def populate_actual_structure_from_salary_structure(doc, method=None):
    """
    Populate Actual Structure child tables on Salary Slip with FULL monthly amounts (prefer formulas).
    - Reads Salary Structure child rows; if 'amount' is present uses it, else if 'formula' exists evaluates it
      with 'base' = assignment.base (if any) and also exposes payment_days/total_working_days in context.
    - Does not overwrite built-in earnings/deductions.
    - Also computes an in-memory prorated total_deduction for UI preview.
    - Additionally computes and sets in-memory:
        doc.actual_gross_pay = sum of actual_structure earnings (full monthly)
        doc.actual_total_deduction = sum of actual_structure deductions (full monthly)
      so client UI can show gross & deduction totals under Actual Structure.
    """
    try:
        if not doc:
            return

        # assignment base for formula evaluation (prefer assignment base)
        assignment_base = _get_assignment_base_for_employee(getattr(doc, "employee", None))

        # If assignment_base is zero/empty, try to infer base from doc.earnings (ERPNext populates that)
        if not assignment_base:
            try:
                # search built-in earnings for Basic by name or common abbr
                basic_candidates = (getattr(doc, "earnings", []) or [])
                inferred = None
                for r in basic_candidates:
                    name = (getattr(r, "salary_component", "") or "").strip().lower()
                    abbr = (getattr(r, "abbr", "") or "").strip().lower()
                    if name == "basic" or abbr in ("b", "bas"):
                        # prefer amount, fallback to default_amount
                        amt = getattr(r, "amount", None) or getattr(r, "default_amount", None) or 0
                        try:
                            inferred = flt(amt)
                            if inferred:
                                break
                        except Exception:
                            continue
                # if not found by exact "Basic", fallback to first earnings row's amount (best-effort)
                if not inferred:
                    if basic_candidates:
                        first = basic_candidates[0]
                        amt = getattr(first, "amount", None) or getattr(first, "default_amount", None) or 0
                        try:
                            inferred = flt(amt)
                        except Exception:
                            inferred = 0.0
                if inferred:
                    assignment_base = flt(inferred)
            except Exception:
                # swallow - keep assignment_base as-is (likely 0)
                pass

        # discover actual structure table names on Salary Slip
        try:
            earnings_fieldname_on_slip, deductions_fieldname_on_slip = _discover_actual_structure_table_fields_on_salary_slip()
        except Exception:
            earnings_fieldname_on_slip, deductions_fieldname_on_slip = (None, None)

        # get salary structure doc for employee if available
        ss_doc = _get_salary_structure_doc_for_employee(getattr(doc, "employee", None), getattr(doc, "salary_structure", None))

        def _read_monthly_from_salary_structure(ss):
            if not ss:
                return [], []
            table_fields = [f for f in ss.meta.fields if f.fieldtype == "Table"]
            table_map = {tf.fieldname: ss.get(tf.fieldname) or [] for tf in table_fields}
            earnings_table = None
            deductions_table = None
            for name in table_map:
                ln = (name or "").lower()
                if "earn" in ln and earnings_table is None:
                    earnings_table = name
                if ("deduct" in ln or "deduction" in ln) and deductions_table is None:
                    deductions_table = name
            names = list(table_map.keys())
            if not earnings_table and names:
                earnings_table = names[0]
            if not deductions_table and len(names) >= 2:
                deductions_table = names[1]
            return table_map.get(earnings_table, []) or [], table_map.get(deductions_table, []) or []

        monthly_src_earnings, monthly_src_deductions = ([], [])
        if ss_doc:
            try:
                monthly_src_earnings, monthly_src_deductions = _read_monthly_from_salary_structure(ss_doc)
            except Exception:
                monthly_src_earnings, monthly_src_deductions = [], []

        # fallback: use doc.earnings/doc.deductions (built-in) if salary structure missing
        if not monthly_src_earnings:
            monthly_src_earnings = getattr(doc, "earnings", []) or []
        if not monthly_src_deductions:
            monthly_src_deductions = getattr(doc, "deductions", []) or []

        # Build actual (FULL monthly) rows using amount or formula
        actual_earn_rows = []
        for row in (monthly_src_earnings or []):
            comp, monthly_amt = _extract_component_amount_from_ss_row(
                row,
                assignment_base,
                getattr(doc, "payment_days", None),
                getattr(doc, "total_working_days", None),
            )
            if not comp:
                continue
            # Write monthly amount and set base to assignment_base for clarity
            actual_earn_rows.append({"salary_component": comp, "base": flt(assignment_base), "amount": flt(monthly_amt)})

        actual_ded_rows = []
        for row in (monthly_src_deductions or []):
            comp, monthly_amt = _extract_component_amount_from_ss_row(
                row,
                assignment_base,
                getattr(doc, "payment_days", None),
                getattr(doc, "total_working_days", None),
            )
            if not comp:
                continue
            actual_ded_rows.append({"salary_component": comp, "base": flt(assignment_base), "amount": flt(monthly_amt)})

        # safe append helper
        def _clear_and_fill(fieldname, rows):
            if not fieldname or not hasattr(doc, fieldname):
                return
            try:
                # clear existing
                try:
                    doc.set(fieldname, [])
                except Exception:
                    # older frappe versions may not allow set; try assign
                    try:
                        setattr(doc, fieldname, [])
                    except Exception:
                        pass
                for r in (rows or []):
                    try:
                        # doc.append will accept dict; doc.append may throw on mismatch — ignore single row errors
                        doc.append(fieldname, {"salary_component": r.get("salary_component"), "base": r.get("base"), "amount": r.get("amount")})
                    except Exception:
                        try:
                            # fallback shape without base
                            doc.append(fieldname, {"salary_component": r.get("salary_component"), "amount": r.get("amount")})
                        except Exception:
                            pass
            except Exception:
                pass

        # Write into Actual Structure custom tables (top, FULL monthly amounts)
        if earnings_fieldname_on_slip and hasattr(doc, earnings_fieldname_on_slip):
            _clear_and_fill(earnings_fieldname_on_slip, actual_earn_rows)
        elif hasattr(doc, "actual_structure_earnings"):
            _clear_and_fill("actual_structure_earnings", actual_earn_rows)

        if deductions_fieldname_on_slip and hasattr(doc, deductions_fieldname_on_slip):
            _clear_and_fill(deductions_fieldname_on_slip, actual_ded_rows)
        elif hasattr(doc, "actual_structure_deductions"):
            _clear_and_fill("actual_structure_deductions", actual_ded_rows)

        # -------------------------
        # Compute and set full-month Actual Structure totals (gross + deductions)
        # -------------------------
        try:
            actual_gross = flt(sum([flt(r.get("amount", 0) or 0) for r in (actual_earn_rows or [])]))
            actual_total_ded = flt(sum([flt(r.get("amount", 0) or 0) for r in (actual_ded_rows or [])]))

            # Try to set on doc in multiple ways (doc.set / setattr / __dict__) so deep-copied docs also show the fields.
            set_done = False
            try:
                # try using doc.set if available (works with real Document)
                try:
                    doc.set("actual_gross_pay", actual_gross)
                    set_done = True
                except Exception:
                    # some in-memory doc copies may not support doc.set
                    pass
                if not set_done:
                    try:
                        setattr(doc, "actual_gross_pay", actual_gross)
                        set_done = True
                    except Exception:
                        pass
                if not set_done:
                    try:
                        doc.__dict__["actual_gross_pay"] = actual_gross
                        set_done = True
                    except Exception:
                        pass
            except Exception:
                pass

            set_done = False
            try:
                try:
                    doc.set("actual_total_deduction", actual_total_ded)
                    set_done = True
                except Exception:
                    pass
                if not set_done:
                    try:
                        setattr(doc, "actual_total_deduction", actual_total_ded)
                        set_done = True
                    except Exception:
                        pass
                if not set_done:
                    try:
                        doc.__dict__["actual_total_deduction"] = actual_total_ded
                        set_done = True
                    except Exception:
                        pass
            except Exception:
                pass
        except Exception:
            # ignore any error computing totals
            pass

        # -------------------------
        # Compute in-memory prorated total deduction (for UI preview)
        # -------------------------
        try:
            payment_days = flt(getattr(doc, "payment_days", 0) or 0)
            total_working_days = flt(getattr(doc, "total_working_days", 0) or 0)
            ratio = (float(payment_days) / float(total_working_days)) if total_working_days else 1.0
            ratio = max(0.0, min(1.0, ratio))

            prorated_total_ded = 0.0
            # prefer salary-structure derived deduction rows (actual_ded_rows hold monthly amounts)
            for r in (actual_ded_rows or []):
                monthly_amt = r.get("amount", 0) or 0
                prorated_total_ded += flt(monthly_amt * ratio)

            # fallback: if no monthly deductions but doc.deductions present, sum doc.deductions
            if not actual_ded_rows and getattr(doc, "deductions", None):
                for r in (getattr(doc, "deductions") or []):
                    prorated_total_ded += flt(getattr(r, "amount", 0) or 0)

            if hasattr(doc, "total_deduction"):
                try:
                    doc.total_deduction = flt(prorated_total_ded)
                except Exception:
                    pass
        except Exception:
            pass

    except Exception:
        frappe.log_error(frappe.get_traceback(), "populate_actual_structure_from_salary_structure failed")
        return


# -------------------------
# No-op: keep previous override removed (safety)
# -------------------------
def overwrite_erpnext_earnings_with_monthly(doc, method=None):
    return


# -------------------------
# Preview API (used by client-side JS)
# -------------------------
@frappe.whitelist()
def get_actual_structure_preview(doc):
    """
    Accepts JSON or dict payload representing a Salary Slip document (client-side).
    Returns the Actual Structure (full monthly) rows and the current ERPNext built-in earnings/deductions (as-is).
    Also returns the computed prorated total deduction for the supplied payment_days/total_working_days.
    Additionally returns actual gross and actual total deduction (full-month) so client can show them.
    """
    try:
        if isinstance(doc, str):
            try:
                doc = json.loads(doc)
            except Exception:
                return {"error": True, "message": "Invalid JSON for doc"}

        if not isinstance(doc, dict):
            return {"error": True, "message": "Invalid doc payload"}

        doc.setdefault("doctype", "Salary Slip")
        ss = frappe.get_doc(doc)

        # normalize numeric fields
        ss.payment_days = flt(getattr(ss, "payment_days", 0) or 0)
        ss.total_working_days = flt(getattr(ss, "total_working_days", 0) or 0)

        # populate actual_structure on the in-memory doc (full monthly)
        populate_actual_structure_from_salary_structure(ss, method="preview")

        earn_field, ded_field = _discover_actual_structure_table_fields_on_salary_slip()

        def collect_actual(fn):
            rows = getattr(ss, fn, []) if fn else []
            out = []
            for r in (rows or []):
                out.append({"salary_component": getattr(r, "salary_component", None), "base": getattr(r, "base", 0), "amount": getattr(r, "amount", 0)})
            return out

        # ERPNext built-in earnings/deductions (as on the in-memory doc)
        erp_earn = []
        for r in (getattr(ss, "earnings", []) or []):
            erp_earn.append({"salary_component": getattr(r, "salary_component", None), "base": getattr(r, "base", 0), "amount": getattr(r, "amount", 0)})

        erp_ded = []
        for r in (getattr(ss, "deductions", []) or []):
            erp_ded.append({"salary_component": getattr(r, "salary_component", None), "base": getattr(r, "base", 0), "amount": getattr(r, "amount", 0)})

        # compute prorated total deduction (mirror logic above)
        prorated_total_ded = 0.0
        try:
            ratio = (float(ss.payment_days) / float(ss.total_working_days)) if ss.total_working_days else 1.0
            ratio = max(0.0, min(1.0, ratio))
            rows_for_monthly = getattr(ss, ded_field) if ded_field else getattr(ss, "actual_structure_deductions", [])
            if rows_for_monthly:
                for r in (rows_for_monthly or []):
                    monthly_amt = getattr(r, "amount", 0) or 0
                    prorated_total_ded += flt(monthly_amt * ratio)
            else:
                for r in (getattr(ss, "deductions") or []):
                    prorated_total_ded += flt(getattr(r, "amount", 0) or 0)
        except Exception:
            prorated_total_ded = 0.0

        # collect actual gross & ded values if present on doc (populated by the helper above)
        actual_gross = flt(getattr(ss, "actual_gross_pay", 0) or 0)
        actual_total_ded = flt(getattr(ss, "actual_total_deduction", 0) or 0)

        return {
            "error": False,
            "actual": {"earnings": collect_actual(earn_field), "deductions": collect_actual(ded_field), "gross": actual_gross, "total_deduction": actual_total_ded},
            "erpnext": {"earnings": erp_earn, "deductions": erp_ded},
            # convenience: client can use this to set total_deduction on the form immediately
            "monthly_total_deduction": flt(prorated_total_ded),
        }

    except Exception:
        return {"error": True, "message":  frappe.get_traceback()}
