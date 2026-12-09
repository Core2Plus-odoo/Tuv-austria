import json
import logging

from lxml import etree

_logger = logging.getLogger(__name__)

# Contract > Certification Services Offered: the two fixed rows (Service 1 / 2) became a
# list of lines. Keep the old data aside here (the field removal would drop the link
# tables); post-migrate turns it into lines.


def _exists(cr, table, column=None):
    if column:
        cr.execute("SELECT 1 FROM information_schema.columns WHERE table_name = %s AND column_name = %s",
                   (table, column))
    else:
        cr.execute("SELECT 1 FROM information_schema.tables WHERE table_name = %s", (table,))
    return bool(cr.fetchone())


def migrate(cr, version):
    for n in (1, 2):
        table = 'sale_order_contract_service_%d_rel' % n
        if _exists(cr, table) and not _exists(cr, table + '_old'):
            cr.execute('CREATE TABLE "%s_old" AS SELECT * FROM "%s"' % (table, table))
            _logger.info('%s kept as %s_old', table, table)
        column = 'contract_accreditation_%d' % n
        if _exists(cr, 'sale_order', column):
            cr.execute('ALTER TABLE sale_order RENAME COLUMN "%s" TO "%s_old"' % (column, column))

    # The stored views of this module still name the old fields until each is reloaded,
    # and the first reloaded view is checked together with the others: take the old
    # fields out of them beforehand.
    old_fields = {'contract_service_1_ids', 'contract_service_2_ids',
                  'contract_accreditation_1', 'contract_accreditation_2'}
    cr.execute("""
        SELECT v.id, v.arch_db
          FROM ir_ui_view v
          JOIN ir_model_data d ON d.model = 'ir.ui.view' AND d.res_id = v.id
         WHERE d.module = 'tuv_austria_customization'
           AND v.arch_db::text ~ 'contract_(service_[12]_ids|accreditation_[12])'
    """)
    for view_id, arch_db in cr.fetchall():
        new_arch = {}
        for lang, arch in (arch_db or {}).items():
            root = etree.fromstring(arch.encode())
            for node in [n for n in root.iter('field') if n.get('name') in old_fields]:
                node.getparent().remove(node)
            new_arch[lang] = etree.tostring(root, encoding='unicode')
        cr.execute('UPDATE ir_ui_view SET arch_db = %s WHERE id = %s', (json.dumps(new_arch), view_id))
        _logger.info('old service fields taken out of view %s', view_id)
