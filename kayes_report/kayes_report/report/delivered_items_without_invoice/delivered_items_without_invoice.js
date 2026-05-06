frappe.query_reports["Delivered Items without Invoice"] = {
  filters: [
    {
      fieldname: "company",
      label: __("Company"),
      fieldtype: "Link",
      options: "Company",
      default: frappe.defaults.get_user_default("Company"),
      reqd: 1
    },
    {
      fieldname: "customer",
      label: __("Customer"),
      fieldtype: "Link",
      options: "Customer"
    },
    {
      fieldname: "project",
      label: __("Project"),
      fieldtype: "Link",
      options: "Project"
    },
    {
      fieldname: "dt_from",
      label: __("From Date"),
      fieldtype: "Date"
    },
    {
      fieldname: "dt_to",
      label: __("To Date"),
      fieldtype: "Date"
    }
  ],

  tree: true,

  // ✅ مهم: لا تفتح الأصناف تلقائياً
  initial_depth: 0,

  onload: function (report) {
    // ✅ اخفاء أزرار Expand All / Collapse All
    frappe.dom.set_style(`
      button[data-label="Expand%20All"], button[data-label="Collapse%20All"] { display:none !important; }
      .dt-tree__toggle-all, .dt-tree__toggle-all-btn, .tree-toggle-all { display:none !important; }
    `);
  },

  formatter: function (value, row, column, data) {
    if (value === undefined || value === null) return "";

    // ✅ خلي اسم الـ SO (Parent) clickable من عمود الشجرة
    if (column.fieldname === "name" && data && data.is_group && data.so) {
      return `<a href="/app/sales-order/${encodeURIComponent(data.so)}"><b>${frappe.utils.escape_html(data.so)}</b></a>`;
    }

    return value;
  }
};
