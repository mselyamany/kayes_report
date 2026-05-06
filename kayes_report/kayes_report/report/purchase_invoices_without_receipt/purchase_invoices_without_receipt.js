// Copyright (c) 2026, Mohamed Elyamany and contributors
// For license information, please see license.txt

frappe.query_reports["Purchase Invoices Without Receipt"] = {
  filters: [
    {
      fieldname: "company",
      label: __("Company"),
      fieldtype: "Link",
      options: "Company",
      default: frappe.defaults.get_user_default("Company"),
      reqd: 1
    },
    { fieldname: "supplier", label: __("Supplier"), fieldtype: "Link", options: "Supplier" },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
    { fieldname: "to_date", label: __("To Date"), fieldtype: "Date" }
  ],

  tree: true,
  initial_depth: 0,
  add_total_row: false, // Total اليدوي

  onload: function () {
    // اخفاء Expand/Collapse All
    frappe.dom.set_style(`
      button[data-label="Expand%20All"], button[data-label="Collapse%20All"] { display:none !important; }
      .dt-tree__toggle-all, .dt-tree__toggle-all-btn, .tree-toggle-all { display:none !important; }
    `);
  },

  formatter: function (value, row, column, data) {
    if (value === undefined || value === null) return "";

    // Total row
    if (data && data.is_total) {
      if (column.fieldname === "name") return `<b>${__("Total")}</b>`;
      return `<b>${value}</b>`;
    }

    // Parent clickable (PO)
    if (column.fieldname === "name" && data && data.is_group && data.po) {
      return `<a href="/app/purchase-order/${encodeURIComponent(data.po)}">
                <b>${frappe.utils.escape_html(data.po)}</b>
              </a>`;
    }

    return value;
  }
};


