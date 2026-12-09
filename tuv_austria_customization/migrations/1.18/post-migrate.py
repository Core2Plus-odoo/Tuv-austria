from odoo import SUPERUSER_ID, api


def _exists(cr, table, column=None):
    if column:
        cr.execute("SELECT 1 FROM information_schema.columns WHERE table_name = %s AND column_name = %s",
                   (table, column))
    else:
        cr.execute("SELECT 1 FROM information_schema.tables WHERE table_name = %s", (table,))
    return bool(cr.fetchone())


def migrate(cr, version):
    """Service 1 / Service 2 of each order -> lines of Certification Services Offered."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    Line = env['tuv.contract.service.line']
    for n in (1, 2):
        standards = {}
        table = 'sale_order_contract_service_%d_rel_old' % n
        if _exists(cr, table):
            cr.execute('SELECT order_id, standard_id FROM "%s"' % table)
            for order_id, standard_id in cr.fetchall():
                standards.setdefault(order_id, []).append(standard_id)
        bodies = {}
        column = 'contract_accreditation_%d_old' % n
        if _exists(cr, 'sale_order', column):
            cr.execute('SELECT id, "%s" FROM sale_order WHERE "%s" IS NOT NULL AND "%s" != \'\''
                       % (column, column, column))
            bodies = dict(cr.fetchall())
        for order_id in sorted(set(standards) | set(bodies)):
            if Line.search_count([('order_id', '=', order_id), ('sequence', '=', n)]):
                continue
            Line.create({
                'order_id': order_id,
                'sequence': n,
                'standard_ids': [(6, 0, standards.get(order_id, []))],
                'accreditation': bodies.get(order_id) or False,
            })
