import frappe

@frappe.whitelist()
def return_book(transaction_id):
    # Fetch the Library Transaction document by ID
    transaction = frappe.get_doc("Library Transaction", transaction_id)
    
    # Mark the transaction as returned
    transaction.status = "Returned"
    transaction.save()
    
    # Log info for debugging
    log_example()
    
    # Prepare data for real-time chart update
    data = {
        'label': frappe.utils.nowtime(),  # Current time as label on X-axis
        'points': [1]                     # Increment Y-axis by 1
    }
    frappe.publish_realtime('book_return_event', data)
    
    return "Book returned successfully"

def log_example():
    # Logger named by site, typical format: frappe.web-[sitename]
    logger_name = f"frappe.web-{frappe.local.site}"
    logger = frappe.loggers.get(logger_name)

    if logger:
        logger.debug("This is a DEBUG message")
        logger.info("This is an INFO message")
        logger.warning("This is a WARNING message")
        logger.error("This is an ERROR message")
    else:
        # fallback to default frappe logger if none found
        frappe.logger().info("Logger not found, using default logger")

# import frappe

# def copy_custom_fields_from_sales_order(doc, method):
#     """
#     Copy custom fields (purity, stone_weight) from Sales Order Item
#     to Sales Invoice Item when creating a Sales Invoice.
#     """
#     for item in doc.items:
#         # Ensure the invoice item is linked to a sales order item
#         if item.sales_order and item.sales_order_item:
#             so_item = frappe.get_doc("Sales Order Item", item.sales_order_item)

#             # Copy the custom fields
#             item.purity = so_item.purity
#             item.stone_weight = so_item.stone_weight

# import frappe

# def copy_custom_fields_from_sales_order(doc, method):
#     """
#     Copy purity and stone_weight from linked Sales Order Item to Sales Invoice Item
#     """
#     for item in doc.items:
#         # Only process if linked to a Sales Order
#         if item.sales_order and item.so_detail:
#             try:
#                 so_item = frappe.get_doc("Sales Order Item", item.so_detail)
#                 # Copy fields
#                 item.purity = so_item.purity
#                 item.stone_weight = so_item.stone_weight
#             except frappe.DoesNotExistError:
#                 # Skip if the linked Sales Order Item does not exist
#                 pass
import frappe

def copy_purity_stone_weight(doc, method):
    """
    Copy 'purity' and 'stone_weight' from Sales Order Item 
    to Sales Invoice Item when Sales Invoice is created from a Sales Order.
    """
    for item in doc.items:
        # Check if this item came from a Sales Order
        if item.so_detail:
            so_item = frappe.get_doc("Sales Order Item", item.so_detail)
            
            # Copy values safely
            item.purity = so_item.purity
            item.stone_weight = so_item.stone_weight
