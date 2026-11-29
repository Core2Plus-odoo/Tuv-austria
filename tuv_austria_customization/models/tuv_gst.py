import re

from odoo import api, fields, models

# words of a region name -> word of the provincial sales tax's name (e.g. "16% S Pun")
GST_TAX_KEYS = {
    'sindh': 'sindh', 'punjab': 'pun', 'ict': 'ict', 'islamabad': 'ict',
    'balochistan': 'balo', 'kpk': 'kp', 'khyber': 'kp', 'ajk': 'ajk', 'kashmir': 'ajk',
}


class TuvGst(models.Model):
    """GST (provincial sales tax on services) of a region: Sales > Configuration > GST.

    Picked on the sales order (Proposal and Contract tabs), it fills the sales tax of the
    Summary of Cost and of the contract's charges, and the invoice uses its tax."""

    _name = 'tuv.gst'
    _description = 'GST by Region'
    _order = 'sequence, name'

    name = fields.Char(string='Region', required=True)
    sequence = fields.Integer(default=10)
    rate = fields.Float(string='GST Rate (%)', digits=(5, 2), required=True)
    tax_id = fields.Many2one(
        'account.tax', string='Invoice Tax', domain=[('type_tax_use', '=', 'sale')],
        help='The sales tax put on the invoice lines of an order with this GST.')
    active = fields.Boolean(default=True)

    @api.depends('name', 'rate')
    def _compute_display_name(self):
        for gst in self:
            gst.display_name = '%s (%s%%)' % (gst.name, ('%.2f' % gst.rate).rstrip('0').rstrip('.'))

    @api.onchange('tax_id')
    def _onchange_tax_id(self):
        if self.tax_id:
            self.rate = self.tax_id.amount

    @api.model
    def _link_provincial_taxes(self):
        """Data: give each region the provincial sales tax of its name and rate, when the
        company has one ("16% S Pun", "13% S Sindh" ...)."""
        taxes = self.env['account.tax'].search([('type_tax_use', '=', 'sale'),
                                                ('amount_type', '=', 'percent')])
        for gst in self.search([('tax_id', '=', False)]):
            words = re.findall(r'[a-z]+', gst.name.lower())
            keys = {GST_TAX_KEYS[w] for w in words if w in GST_TAX_KEYS}
            match = taxes.filtered(lambda t: t.amount == gst.rate and any(
                re.search(r'\b%s\b' % k, t.name.lower()) for k in keys))
            if match:
                gst.tax_id = match[:1]
