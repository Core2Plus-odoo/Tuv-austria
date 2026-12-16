from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """Surveillance dates now follow the Certificate Decision Date instead of Audit date St.1."""
    env = api.Environment(cr, SUPERUSER_ID, {})
    surveillances = env['project.project'].with_context(active_test=False).search(
        [('surveillance_parent_id', '!=', False)])
    for surveillance in surveillances:
        surveillance.md_audit_date_surveillance = \
            surveillance.surveillance_parent_id._surveillance_date(surveillance.surveillance_no)
