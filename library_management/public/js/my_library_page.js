frappe.pages['my-library-page'].on_page_load = function(wrapper) {
    console.log("✅ My Library Page JS loaded");

    const route = frappe.get_route();
    console.log("Current route:", route);

    if (route[0] === "my-library-page") {
        console.log("📚 This runs only on My Library Page");

        const page = frappe.ui.make_app_page({
            parent: wrapper,
            title: 'My Library Page',
            single_column: true
        });

        page.set_indicator('Pending', 'orange');
        page.set_title_sub('Custom Library Page View');

        // Primary action button
        page.set_primary_action('New', () => {
            create_new();
        }, 'octicon octicon-plus');

        // Clear defaults
        page.clear_menu();
        page.clear_actions();

        // MENU DROPDOWN
        page.add_menu_item('Send Email', () => open_email_dialog());
        page.add_menu_item('Export Data', () => {
            frappe.msgprint(__('Export started...'));
        }, true);

        // ACTIONS DROPDOWN
        page.add_action_item('Delete Selected', () => delete_items());
        page.add_action_item('Mark as Done', () => {
            frappe.msgprint(__('Marked as done!'));
        });

        // INNER BUTTONS
        page.add_inner_button('New Post', () => {
            frappe.msgprint(__('Post created!'));
        }, 'Make');
        page.change_inner_button_type('New Post', 'Make', 'danger');

        page.add_inner_button('New Article', () => {
            frappe.msgprint(__('Article created!'));
        }, 'Make');
        page.change_inner_button_type('New Article', 'Make', 'danger');

        page.add_inner_button('Refresh Data', () => {
            frappe.msgprint(__('Data refreshed!'));
        });

        // Add Status select field to the page toolbar
        let field = page.add_field({
            label: 'Status',
            fieldtype: 'Select',
            fieldname: 'status',
            options: ['Open', 'Closed', 'Cancelled'],
            change() {
                console.log('Selected status:', field.get_value());
                frappe.msgprint(__('Status changed to {0}', [field.get_value()]));
            }
        });

        // Page HTML (only once)
        page.main.html(`
            <div>
                <h2>Hello from My Library Page</h2>
                <p>Select something and try the Actions dropdown above.</p>
                <a href="/app/article">Go to Articles</a>
            </div>
        `);
    }
};

// Primary action handler
function create_new() {
    frappe.msgprint(__('You clicked the New button!'));
}

// Menu action handler
function open_email_dialog() {
    frappe.prompt(
        [
            {
                label: 'Recipient Email',
                fieldname: 'email',
                fieldtype: 'Data',
                reqd: 1
            },
            {
                label: 'Message',
                fieldname: 'message',
                fieldtype: 'Small Text'
            }
        ],
        (values) => {
            frappe.msgprint(__('Email sent to {0}', [values.email]));
        },
        __('Send Email'),
        __('Send')
    );
}

// Actions dropdown handler
function delete_items() {
    frappe.confirm(
        __('Are you sure you want to delete the selected items?'),
        () => {
            frappe.msgprint(__('Items deleted.'));
        }
    );
}
frappe.pages['my-library-page'].on_page_load = function(wrapper) {
    console.log("✅ My Library Page JS loaded");

    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'My Library Page',
        single_column: true
    });

    // Add container for members list
    page.main.html(`
        <div>
            <h2>📚 Welcome to My Library</h2>
            <p>Below are the most recent Library Members:</p>
            <div class="recent-members">Loading...</div>
        </div>
    `);

    // Fetch latest Library Members
    frappe.call({
        method: 'frappe.client.get_list',
        args: {
            doctype: 'Library Member',
            fields: ['name', 'first_name', 'last_name'],
            order_by: 'creation desc',
            limit_page_length: 5
        },
        callback: function(r) {
            if (r.message && r.message.length > 0) {
                let html = '<ul>';
                r.message.forEach(member => {
                    // Format as clickable link
                    let link_html = frappe.format(member.name, {
                        fieldtype: 'Link',
                        options: 'Library Member'
                    });

                    html += `<li>${link_html} - ${member.first_name} ${member.last_name}</li>`;
                });
                html += '</ul>';

                $('.recent-members').html(html);
            } else {
                $('.recent-members').html('<p>No members found.</p>');
            }
        }
    });
};

