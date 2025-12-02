import frappe
from collections import defaultdict

@frappe.whitelist()
def get_quotations_with_total():
    quotations = frappe.get_all(
        "Quotation",
        filters=[["grand_total", ">", 4000]],
        fields=["title", "grand_total","transaction_date"],
        order_by="modified desc"
    )
    return quotations

import frappe
from collections import defaultdict

@frappe.whitelist()
def sum_rates_by_item_code():
    # Get all Quotation Items: quotation ID, item_code, and rate
    items = frappe.get_all(
        "Quotation Item",
        fields=["parent", "item_code", "rate"]
    )

    # Dictionary to hold sum of rates per item_code per quotation
    rate_sums = defaultdict(float)

    for item in items:
        key = (item.parent, item.item_code)  # (Quotation ID, Item Code)
        rate_sums[key] += item.rate or 0

    # Format the result
    result = []
    for (quotation_id, item_code), total_rate in rate_sums.items():
        result.append({
            "quotation_id": quotation_id,
            "item_code": item_code,
            "total_rate": total_rate
        })

    return result

import frappe
from frappe import _

@frappe.whitelist()
def update_material_cost_from_quotation(quotation_name):
    if not quotation_name:
        frappe.throw(_("Quotation name is required"))

    try:
        doc = frappe.get_doc("Quotation", quotation_name)

        updated_items = []

        for item in doc.items:
            item.custom_material_cost = item.rate
            updated_items.append({
                "quotation_item": item.name,
                "item_code": item.item_code,
                "custom_material_cost": item.custom_material_cost
            })

        doc.save()  # Will be rolled back automatically if exception raised

        return {
            "message": "Material costs updated successfully in Quotation Items.",
            "updated_items": updated_items
        }

    except Exception as e:
        frappe.throw(_("Failed to update material costs: {0}").format(str(e)))



