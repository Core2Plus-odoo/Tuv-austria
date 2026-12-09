import logging

_logger = logging.getLogger(__name__)

# Application Review > Standards became a many2many (several standards): the old
# dropdown column is kept aside here and turned into links by post-migrate.


def migrate(cr, version):
    cr.execute("""
        SELECT 1 FROM information_schema.columns
         WHERE table_name = 'sale_order' AND column_name = 'rf_standards'
    """)
    if cr.fetchone():
        cr.execute('ALTER TABLE sale_order RENAME COLUMN rf_standards TO rf_standards_old')
        _logger.info('sale_order.rf_standards kept as rf_standards_old')

    # the stored views still name the old field until reloaded: rename it beforehand
    pattern = r'\mrf_standards\M'
    cr.execute("""
        UPDATE ir_ui_view v
           SET arch_db = regexp_replace(v.arch_db::text, %s, 'rf_standard_ids', 'g')::jsonb
          FROM ir_model_data d
         WHERE d.model = 'ir.ui.view' AND d.res_id = v.id
           AND d.module = 'tuv_austria_customization'
           AND v.arch_db::text ~ %s
    """, (pattern, pattern))
