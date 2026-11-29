import json
import logging

_logger = logging.getLogger(__name__)

# Audit team > "Other participants" was typed in; it became a pick list of auditors
# (md_other_participant_ids). The old text is kept aside (md_other_participants_old) and
# matched to contacts by post-migrate.


def migrate(cr, version):
    for table in ('project_project', 'project_task'):
        cr.execute("""
            SELECT 1 FROM information_schema.columns
             WHERE table_name = %s AND column_name = 'md_other_participants'
        """, (table,))
        if cr.fetchone():
            cr.execute('ALTER TABLE %s RENAME COLUMN md_other_participants '
                       'TO md_other_participants_old' % table)
            _logger.info('%s.md_other_participants kept as md_other_participants_old', table)

    # stored views (this module and tuv_audit_reports, which places fields after it)
    # still name the old field until reloaded: rename it beforehand
    cr.execute("SELECT id, arch_db FROM ir_ui_view WHERE arch_db::text LIKE '%md_other_participants%'")
    for view_id, arch_db in cr.fetchall():
        new_arch = {lang: arch.replace('md_other_participants', 'md_other_participant_ids')
                    for lang, arch in (arch_db or {}).items()}
        cr.execute('UPDATE ir_ui_view SET arch_db = %s WHERE id = %s', (json.dumps(new_arch), view_id))
        _logger.info('md_other_participants renamed in view %s', view_id)
