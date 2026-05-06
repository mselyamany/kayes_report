frappe.query_reports["Invoice without Delivered Items"] = {
  filters: [
    {
      fieldname: "company",
      label: __("Company"),
      fieldtype: "Link",
      options: "Company",
      default: frappe.defaults.get_user_default("Company"),
      reqd: 1
    },
    { fieldname: "customer", label: __("Customer"), fieldtype: "Link", options: "Customer" },
    { fieldname: "project", label: __("Project"), fieldtype: "Link", options: "Project" },
    { fieldname: "dt_from", label: __("From Date"), fieldtype: "Date" },
    { fieldname: "dt_to", label: __("To Date"), fieldtype: "Date" }
  ],

  tree: true,
  initial_depth: 0,

  // ✅ إجمالي يدوي (لا تستخدم الافتراضي)
  add_total_row: false,

  onload: function () {
    frappe.dom.set_style(`
      button[data-label="Expand%20All"], button[data-label="Collapse%20All"] { display:none !important; }
      .dt-tree__toggle-all, .dt-tree__toggle-all-btn, .tree-toggle-all { display:none !important; }
    `);
  },

  formatter: function (value, row, column, data) {
    if (value === undefined || value === null) value = "";

    // ✅ Total row اليدوي
    if (data && data.is_total) {
      if (column.fieldname === "name") return `<b>${__("Total")}</b>`;
      return `<b>${value}</b>`;
    }

    // ✅ Parent clickable
    if (column.fieldname === "name" && data && data.is_group && data.so) {
      return `<a href="/app/sales-order/${encodeURIComponent(data.so)}">
                <b>${frappe.utils.escape_html(data.so)}</b>
              </a>`;
    }

    // ✅ Child rows: اعرض القيم النصية مهما كانت القيمة الأصلية فاضية
    if (data && !data.is_group && !data.is_total) {
      const map = {
        "ordered_qty": data.ordered_qty_txt,
        "billed_qty": data.billed_qty_txt,
        "delivered_qty": data.delivered_qty_txt,
        "pending_delivery_qty": data.pending_qty_txt
      };

      if (map[column.fieldname] !== undefined) {
        return map[column.fieldname] || "";
      }
    }

    return value;
  }
};
