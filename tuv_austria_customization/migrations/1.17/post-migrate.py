from odoo import SUPERUSER_ID, api

from odoo.addons.tuv_austria_customization.models.project_task_mandays import MD_STANDARD


def migrate(cr, version):
    # the standard picked in the old Standards dropdown becomes the first link
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_name = 'sale_order' AND column_name = 'rf_standards_old'
    """)
    if not cr.fetchone():
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    Standard = env['certification.standard']
    labels = dict(MD_STANDARD)
    cr.execute('SELECT id, rf_standards_old FROM sale_order WHERE rf_standards_old IS NOT NULL')
    for order_id, code in cr.fetchall():
        standards = Standard._from_names([labels.get(code, code)])
        if standards:
            env['sale.order'].browse(order_id).write({'rf_standard_ids': [(6, 0, standards.ids)]})
