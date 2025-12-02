def apply(context=None):
    import library_management.patches.stock_entry_patch
    import library_management.patches.purchase_invoice_patch
    print(">>> Monkey patches loaded via boot_session")
