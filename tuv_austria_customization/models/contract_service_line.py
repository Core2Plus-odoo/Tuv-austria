from odoo import fields, models


class TuvContractServiceLine(models.Model):
    """A row of the contract's "Certification Services Offered / ACCREDITATION" table."""

    _name = 'tuv.contract.service.line'
    _description = 'Contract Certification Service'
    _order = 'sequence, id'

    order_id = fields.Many2one('sale.order', string='Order', required=True, ondelete='cascade',
                               index=True)
    sequence = fields.Integer(default=10)
    standard_ids = fields.Many2many(
        'certification.standard', 'tuv_contract_service_line_standard_rel', 'line_id', 'standard_id',
        string='Standard(s)')
    accreditation = fields.Char(string='Accreditation Body')
