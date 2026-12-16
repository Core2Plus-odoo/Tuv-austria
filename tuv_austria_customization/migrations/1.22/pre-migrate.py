import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    # 1.21 added atjf_approved_once (MDC / ATJF approved once) and 1.20 took it out again.
    # A database that ran 1.21 still has the field in its stored views, and every view
    # check then fails on the missing field: take it out of the views before they load.
    cr.execute("""
        UPDATE ir_ui_view
           SET arch_db = (
               SELECT jsonb_object_agg(
                          lang,
                          replace(replace(arch, '<field name="atjf_approved_once" invisible="1"/>', ''),
                                  ' or atjf_approved_once"', '"'))
                 FROM jsonb_each_text(arch_db) AS t(lang, arch))
         WHERE arch_db::text LIKE '%%atjf_approved_once%%'
    """)
    _logger.info('atjf_approved_once taken out of %s stored view(s)', cr.rowcount)
