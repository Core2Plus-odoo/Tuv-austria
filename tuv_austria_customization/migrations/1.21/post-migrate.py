import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    # Projects whose MDC / ATJF was approved before: the chatter keeps the approval even when
    # the ATJF went back to draft later. Their 1st / 2nd Surveillance copies count as approved too.
    cr.execute("""
        UPDATE project_project p
           SET atjf_approved_once = TRUE
         WHERE p.atjf_state = 'reviewed'
            OR EXISTS (SELECT 1 FROM mail_message m
                        WHERE m.model = 'project.project' AND m.res_id = p.id
                          AND m.body ILIKE '%%ATJF reviewed and approved%%')
    """)
    _logger.info('MDC / ATJF approved once: %s project(s)', cr.rowcount)
    cr.execute("""SELECT 1 FROM information_schema.columns
                   WHERE table_name = 'project_project' AND column_name = 'surveillance_parent_id'""")
    if cr.fetchone():
        cr.execute("""
            UPDATE project_project s
               SET atjf_approved_once = TRUE
              FROM project_project p
             WHERE s.surveillance_parent_id = p.id AND p.atjf_approved_once
        """)
        _logger.info('MDC / ATJF approved once on %s surveillance(s)', cr.rowcount)
