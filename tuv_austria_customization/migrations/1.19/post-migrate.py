import re

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """The old typed "Other participants" -> the contacts of those names. A name that
    matches no contact stays in the column md_other_participants_old."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    Partner = env['res.partner'].with_context(active_test=False)
    for table, model in (('project_project', 'project.project'), ('project_task', 'project.task')):
        cr.execute("""
            SELECT 1 FROM information_schema.columns
             WHERE table_name = %s AND column_name = 'md_other_participants_old'
        """, (table,))
        if not cr.fetchone():
            continue
        cr.execute("SELECT id, md_other_participants_old FROM %s "
                   "WHERE coalesce(md_other_participants_old, '') != ''" % table)
        for record_id, text in cr.fetchall():
            partners = Partner.browse()
            for name in filter(None, (n.strip() for n in re.split(r'[,;/\n]| and ', text))):
                partners |= Partner.search([('name', '=ilike', name)], limit=1)
            if partners:
                env[model].browse(record_id).write({'md_other_participant_ids': [(6, 0, partners.ids)]})
