# Copyright (c) 2025, Mohamed Elyamany and contributors
# For license information, please see license.txt

# import frappe


import frappe
from frappe import _

def execute(filters=None):
    filters = filters or {}
    columns = get_columns()
    data = get_data(filters)
    return columns, data


def get_columns():
    return [
        {"fieldname": "name", "label": _("Sales Order"), "fieldtype": "Data", "width": 360},

        {"fieldname": "transaction_date", "label": _("Date"), "fieldtype": "Date", "width": 110},
        {"fieldname": "customer_name", "label": _("Customer"), "fieldtype": "Data", "width": 220},
        {"fieldname": "project", "label": _("Project"), "fieldtype": "Link", "options": "Project", "width": 160},

        {"fieldname": "ordered_qty", "label": _("Ordered"), "fieldtype": "Float", "width": 95},
        {"fieldname": "delivered_qty", "label": _("Delivered"), "fieldtype": "Float", "width": 95},
        {"fieldname": "billed_qty", "label": _("Billed"), "fieldtype": "Float", "width": 110},
        {"fieldname": "pending_invoice_qty", "label": _("Pending Invoice"), "fieldtype": "Float", "width": 120},
    ]


def get_data(filters):
    dt_from = filters.get("dt_from") or filters.get("from_date")
    dt_to = filters.get("dt_to") or filters.get("to_date")
    company = filters.get("company")
    customer = filters.get("customer")
    project = filters.get("project")

    conditions = ["so.docstatus = 1"]
    values = {}

    if company:
        conditions.append("so.company = %(company)s")
        values["company"] = company

    if customer:
        conditions.append("so.customer = %(customer)s")
        values["customer"] = customer

    if project:
        conditions.append("so.project = %(project)s")
        values["project"] = project

    if dt_from and dt_to:
        conditions.append("so.transaction_date BETWEEN %(dt_from)s AND %(dt_to)s")
        values["dt_from"] = dt_from
        values["dt_to"] = dt_to
    elif dt_from:
        conditions.append("so.transaction_date >= %(dt_from)s")
        values["dt_from"] = dt_from
    elif dt_to:
        conditions.append("so.transaction_date <= %(dt_to)s")
        values["dt_to"] = dt_to

    where_clause = " AND ".join(conditions)

    # ✅ Net billed per SO Item = Invoice - Return
    billed_subquery = """
        SELECT
            COALESCE(sii.so_detail, orig_sii.so_detail) AS so_item,
            SUM(
                CASE
                    WHEN IFNULL(si.is_return, 0) = 1 THEN -ABS(sii.qty)
                    ELSE ABS(sii.qty)
                END
            ) AS billed_qty
        FROM `tabSales Invoice Item` sii
        INNER JOIN `tabSales Invoice` si ON si.name = sii.parent
        LEFT JOIN `tabSales Invoice Item` orig_sii ON orig_sii.name = sii.sales_invoice_item
        WHERE
            si.docstatus = 1
            AND ABS(sii.qty) > 0
            AND COALESCE(sii.so_detail, orig_sii.so_detail) IS NOT NULL
            AND COALESCE(sii.so_detail, orig_sii.so_detail) != ''
        GROUP BY COALESCE(sii.so_detail, orig_sii.so_detail)
    """

    rows = frappe.db.sql(f"""
        SELECT
            so.name AS so_name,
            so.customer_name,
            so.transaction_date,
            so.project,

            soi.idx,
            soi.item_code,
            soi.item_name,
            soi.qty AS ordered_qty,
            IFNULL(soi.delivered_qty, 0) AS delivered_qty,
            IFNULL(inv.billed_qty, 0) AS billed_qty
        FROM `tabSales Order` so
        INNER JOIN `tabSales Order Item` soi ON soi.parent = so.name
        INNER JOIN `tabItem` it ON it.name = soi.item_code
        LEFT JOIN ({billed_subquery}) inv ON inv.so_item = soi.name
        WHERE
            {where_clause}
            AND IFNULL(it.is_stock_item, 0) = 1
        ORDER BY so.name, soi.idx
    """, values, as_dict=True)

    grouped = {}
    for r in rows:
        grouped.setdefault(r["so_name"], []).append(r)

    data = []

    total_ordered = total_delivered = total_billed = total_pending = 0.0

    for so, items in grouped.items():
        ordered_total = sum((i["ordered_qty"] or 0) for i in items)
        delivered_total = sum((i["delivered_qty"] or 0) for i in items)
        billed_total = sum((i["billed_qty"] or 0) for i in items)

        # ✅ Pending Invoice = Delivered - Billed
        pending_invoice = delivered_total - billed_total

        # لازم يكون فيه تسليم أكبر من الفوترة
        if pending_invoice <= 0:
            continue

        first = items[0]

        data.append({
            "name": so,
            "so": so,
            "customer_name": first["customer_name"],
            "transaction_date": first["transaction_date"],
            "project": first["project"],

            "ordered_qty": float(ordered_total),
            "delivered_qty": float(delivered_total),
            "billed_qty": float(billed_total),
            "pending_invoice_qty": float(pending_invoice),

            "indent": 0,
            "is_group": 1,
        })

        total_ordered += float(ordered_total)
        total_delivered += float(delivered_total)
        total_billed += float(billed_total)
        total_pending += float(pending_invoice)

        for i in items:
            item_pending = (i["delivered_qty"] or 0) - (i["billed_qty"] or 0)
            if item_pending <= 0:
                continue

            data.append({
                "name": f"{i['item_code']}: {i['item_name']}",
                "ordered_qty": float(i["ordered_qty"] or 0),
                "delivered_qty": float(i["delivered_qty"] or 0),
                "billed_qty": float(i["billed_qty"] or 0),
                "pending_invoice_qty": float(item_pending),
                "indent": 1,
                "is_group": 0,
                "is_child": 1,
            })

    data.append({
        "name": _("Total"),
        "ordered_qty": float(total_ordered),
        "delivered_qty": float(total_delivered),
        "billed_qty": float(total_billed),
        "pending_invoice_qty": float(total_pending),
        "indent": 0,
        "is_total": 1,
    })

    return data
