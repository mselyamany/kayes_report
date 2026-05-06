# Copyright (c) 2025, Mohamed Elyamany and contributors
# For license information, please see license.txt

import frappe

import frappe


def execute(filters=None):
    columns = [
        {
            "label": "Sales Invoice",
            "fieldname": "sales_invoice",
            "fieldtype": "Link",
            "options": "Sales Invoice",
            "width": 150,
        },
        {
            "label": "Posting Date",
            "fieldname": "posting_date",
            "fieldtype": "Date",
            "width": 100,
        },
        {
            "label": "Customer",
            "fieldname": "customer",
            "fieldtype": "Link",
            "options": "Customer",
            "width": 150,
        },
        {
            "label": "Company",
            "fieldname": "company",
            "fieldtype": "Link",
            "options": "Company",
            "width": 120,
        },
        {
            "label": "Item Code",
            "fieldname": "item_code",
            "fieldtype": "Link",
            "options": "Item",
            "width": 120,
        },
        {
            "label": "Item Name",
            "fieldname": "item_name",
            "fieldtype": "Data",
            "width": 200,
        },
        {
            "label": "UOM",
            "fieldname": "uom",
            "fieldtype": "Link",
            "options": "UOM",
            "width": 80,
        },
        {
            "label": "Invoiced Qty",
            "fieldname": "invoiced_qty",
            "fieldtype": "Float",
            "width": 110,
        },
        {
            "label": "Delivered Qty",
            "fieldname": "delivered_qty",
            "fieldtype": "Float",
            "width": 110,

},
        {
            "label": "Qty To Deliver",
            "fieldname": "qty_to_deliver",
            "fieldtype": "Float",
            "width": 120,
        },
        {
            "label": "Rate",
            "fieldname": "rate",
            "fieldtype": "Currency",
            "width": 100,
        },
        {
            "label": "Amount",
            "fieldname": "amount",
            "fieldtype": "Currency",
            "width": 120,
        },
    ]

    query = """
        SELECT
            sii.parent AS sales_invoice,
            si.posting_date,
            si.customer,
            si.company,
            sii.item_code,
            sii.item_name,
            sii.uom,
            sii.qty AS invoiced_qty,

            IFNULL(sii.delivered_qty, 0) AS delivered_qty,
            (sii.qty - IFNULL(sii.delivered_qty, 0)) AS qty_to_deliver,

            sii.rate,
            sii.amount

        FROM `tabSales Invoice Item` sii
        JOIN `tabSales Invoice` si ON si.name = sii.parent

        WHERE si.docstatus = 1
        ORDER BY si.posting_date DESC, sii.parent
    """

    rows = frappe.db.sql(query, as_dict=True)

    data = list(rows)

    return columns, data
