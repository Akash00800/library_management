frappe.listview_settings['Library Member'] = {
    add_fields: ['membership_type', 'status'],
    filters: [['status', '=', 'Active']],
    hide_name_column: false,

    get_indicator(doc) {
        if (doc.status === 'Active') {
            return ['Active', 'green', 'status,=,Active'];
        } else if (doc.status === 'Suspended') {
            return ['Suspended', 'red', 'status,=,Suspended'];
        } else {
            return ['Inactive', 'gray', 'status,=,Inactive'];
        }
    },

    formatters: {
        membership_type(val) {
            return `<b>${val}</b>`;
        }
    },

    button: {
        show(doc) {
            return doc.status === 'Active';
        },
        get_label() {
            return 'Go to Member';
        },
        get_description(doc) {
            return `Open ${doc.name}`;
        },
        action(doc) {
            frappe.set_route('Form', 'Library Member', doc.name);
        }
    }
};
