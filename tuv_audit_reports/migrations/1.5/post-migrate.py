import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    # Audit Pack Deadline is now Audit date St.1 + 5 days: fill it on the projects that
    # have a St.1 date and no deadline yet (a deadline entered by hand is kept).
    cr.execute("""
        UPDATE project_project
           SET audit_pack_deadline = md_audit_date_st1 + 5
         WHERE md_audit_date_st1 IS NOT NULL AND audit_pack_deadline IS NULL
    """)
    _logger.info('Audit Pack Deadline filled from Audit date St.1 on %s project(s)', cr.rowcount)
