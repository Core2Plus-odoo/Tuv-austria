import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    # The Reports app is removed: its home screen menu (views/menus.xml is no longer loaded)
    # and its data, the predefined audit forms and the report cards that list them. The data
    # files are no longer loaded either, so nothing is created again on a later upgrade.
    env = api.Environment(cr, SUPERUSER_ID, {})
    plans = env['tuv.audit.plan'].with_context(active_test=False).search([])
    reports = env['tuv.audit.report'].with_context(active_test=False).search([])
    _logger.info('Reports app removed: %s audit form(s), %s report card(s)', len(plans), len(reports))
    plans.unlink()
    reports.unlink()
