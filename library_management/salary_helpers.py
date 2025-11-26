# salary_helpers.py
from __future__ import unicode_literals
import frappe

def compute_prorated_amount(default_amount, payment_days, total_working_days):
    try:
        default_amount = float(default_amount or 0.0)
        if not total_working_days or total_working_days == 0:
            return round(default_amount, 2)
        ratio = float(payment_days or 0) / float(total_working_days)
        return round(default_amount * ratio, 2)
    except Exception:
        return float(default_amount or 0.0)

def populate_actual_structure_from_salary_structure(doc, method=None):
    """
    Called on Salary Slip validate.
    - Finds salary structure (if not set)
    - Reads earning/deduction rows from Salary Structure
    - Populates doc.actual_structure_earnings and doc.actual_structure_deductions
    - For earnings: computes 'base' and prorated 'amount' using payment_days / total_working_days
    """
    # basic guards
    if not getattr(doc, "employee", None) and not getattr(doc, "salary_structure", None):
        return

    # find salary structure name
    ss_name = doc.salary_structure or None
    if not ss_name and getattr(doc, "employee", None):
        # try Salary Structure assignment, employee, or Salary Structure doctype
        ss = frappe.get_all("Salary Structure", filters={"employee": doc.employee}, order_by="modified desc", limit_page_length=1)
        if ss:
            ss_name = ss[0].name
        else:
            # try Salary Structure Assignment
            ss2 = frappe.get_all("Salary Structure Assignment", filters={"employee": doc.employee}, order_by="modified desc", limit_page_length=1)
            if ss2:
                ass = frappe.get_doc("Salary Structure Assignment", ss2[0].name)
                ss_name = ass.get("salary_structure") or ass.get("structure")
            if not ss_name:
                try:
                    emp = frappe.get_doc("Employee", doc.employee)
                    ss_name = getattr(emp, "salary_structure", None) or getattr(emp, "default_salary_structure", None)
                except Exception:
                    ss_name = None

    if not ss_name:
        return

    try:
        ss_doc = frappe.get_doc("Salary Structure", ss_name)
    except Exception:
        return

    # find table fields in salary structure
    table_fields = [f for f in ss_doc.meta.fields if f.fieldtype == "Table"]
    table_map = {tf.fieldname: ss_doc.get(tf.fieldname) or [] for tf in table_fields}

    # heuristics for earnings/deductions table names
    earnings_table = None
    deductions_table = None
    for name in table_map:
        lname = (name or "").lower()
        if "earn" in lname:
            earnings_table = name
        if "deduct" in lname or "deduction" in lname:
            deductions_table = name
    names = list(table_map.keys())
    if not earnings_table and names:
        earnings_table = names[0]
    if not deductions_table and len(names) >= 2:
        deductions_table = names[1]

    # reset existing rows
    if hasattr(doc, "actual_structure_earnings"):
        doc.set("actual_structure_earnings", [])
    if hasattr(doc, "actual_structure_deductions"):
        doc.set("actual_structure_deductions", [])

    # helper to read commonly used fields in salary structure rows
    def extract_defaults(row):
        component = row.get("salary_component") or row.get("component") or row.get("component_name")
        amount = None
        for key in ("amount", "default_amount", "salary_amount", "default", "value"):
            if key in row and row.get(key) is not None:
                amount = row.get(key)
                break
        abbr = row.get("abbr") or row.get("abbreviation") or row.get("short_name") or ""
        ytd = row.get("year_to_date") or row.get("ytd") or 0.0
        return component, float(amount or 0.0), abbr, float(ytd or 0.0)

    payment_days = float(getattr(doc, "payment_days", 0) or 0)
    total_working_days = float(getattr(doc, "total_working_days", 0) or 0)

    # populate earnings (with base & prorated amount)
    if earnings_table:
        for r in table_map.get(earnings_table, []):
            comp, default_amt, ab, ytd = extract_defaults(r)
            if not comp and default_amt == 0:
                continue
            pr_amount = compute_prorated_amount(default_amt, payment_days, total_working_days)
            base_value = pr_amount
            doc.append("actual_structure_earnings", {
                "salary_component": comp,
                "base": base_value,
                "amount": pr_amount,
                "abbr": ab,
                "year_to_date": ytd
            })

    # populate deductions (set base = default, amount = default by default)
    if deductions_table:
        for r in table_map.get(deductions_table, []):
            comp, default_amt, ab, ytd = extract_defaults(r)
            if not comp and default_amt == 0:
                continue
            doc.append("actual_structure_deductions", {
                "salary_component": comp,
                "base": default_amt,
                "amount": default_amt,
                "abbr": ab,
                "year_to_date": ytd
            })

    # set salary_structure on doc if not present
    if not getattr(doc, "salary_structure", None):
        doc.salary_structure = ss_name
