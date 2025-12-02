console.log("✅ library_member.js loaded");

frappe.ui.form.on('Library Member', {
    refresh: function(frm) {
        // Welcome message
        frappe.msgprint(`Welcome ${frm.doc.first_name || "Library Member"}!`);

        // Add Notify Member button
        frm.add_custom_button('Notify Member', function() {
            frappe.call({
                method: 'library_management.api.library.notify_library_member',
                args: {
                    member_name: frm.doc.first_name + ' ' + frm.doc.last_name
                }
            });
        });

        // Add Webpage Stats button
        frm.add_custom_button('View Webpage Stats', () => {
            frappe.call({
                method: 'library_management.api.library.get_webpage_view_stats',
                args: {
                    start_date: '2023-01-01 00:00:00',
                    end_date: '2023-01-31 23:59:59'
                },
                callback: function(r) {
                    if(r.message) {
                        console.log(r.message);
                        frappe.msgprint({
                            title: 'Webpage Stats',
                            message: JSON.stringify(r.message, null, 2),
                            wide: true
                        });
                    }
                }
            });
        });

        // Click me button for existing records
        if (!frm.is_new()) {
            frm.add_custom_button('Click me', () => {
                console.log('Clicked custom button');
            });
        }

        // Intro message if 'details' is empty
        if (!frm.doc.details) {
            frm.set_intro('Please set the value of details', 'blue');
        } else {
            frm.set_intro('');
        }
    }
});
