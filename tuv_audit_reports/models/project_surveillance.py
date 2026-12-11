"""1st and 2nd Surveillance of an audit project.

The 1st Surveillance falls 1 year after Audit date St.1 (Mandays Calculation / ATJF tab),
the 2nd Surveillance 2 years after it. Each one is a project of its own, made from the main
audit project on its first opening: it carries the same tabs and flow (Audit Pack,
Technical Review, Certificate Status), and its technical review is its own.
"""
from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError

SURVEILLANCES = {
    '1': ('1st_surveillance', '1st Surveillance'),
    '2': ('2nd_surveillance', '2nd Surveillance'),
}


class ProjectProject(models.Model):
    _inherit = 'project.project'

    surveillance_parent_id = fields.Many2one(
        'project.project', string='Main Audit Project', readonly=True, copy=False,
        index=True, ondelete='cascade')
    surveillance_no = fields.Selection(
        [('1', '1st Surveillance'), ('2', '2nd Surveillance')],
        string='Surveillance', readonly=True, copy=False)
    surveillance_ids = fields.One2many('project.project', 'surveillance_parent_id',
                                       string='Surveillances')
    surveillance_1_date = fields.Date(string='1st Surveillance Date',
                                      compute='_compute_surveillance_dates')
    surveillance_2_date = fields.Date(string='2nd Surveillance Date',
                                      compute='_compute_surveillance_dates')

    @api.depends('md_audit_date_st1')
    def _compute_surveillance_dates(self):
        for project in self:
            st1 = project.md_audit_date_st1
            project.surveillance_1_date = st1 and st1 + relativedelta(years=1)
            project.surveillance_2_date = st1 and st1 + relativedelta(years=2)

    def _surveillance_date(self, number):
        self.ensure_one()
        return self.md_audit_date_st1 and self.md_audit_date_st1 + relativedelta(years=int(number))

    def write(self, vals):
        res = super().write(vals)
        if 'md_audit_date_st1' in vals:
            # the surveillances move with Audit date St.1
            for project in self.filtered('surveillance_ids'):
                for surveillance in project.surveillance_ids.sudo():
                    surveillance.md_audit_date_surveillance = project._surveillance_date(
                        surveillance.surveillance_no)
        return res

    def action_open_surveillance(self):
        """1st / 2nd Surveillance button: open it, making it on the first click."""
        self.ensure_one()
        number = self.env.context.get('surveillance_no')
        if number not in SURVEILLANCES:
            raise UserError(_('Unknown surveillance.'))
        if not self.md_audit_date_st1:
            raise UserError(_('Enter Audit date St.1 on the Mandays Calculation / ATJF tab first.'))
        audit_type, label = SURVEILLANCES[number]
        surveillance = self.surveillance_ids.filtered(lambda p: p.surveillance_no == number)[:1]
        if not surveillance:
            main = self.sudo()
            surveillance = main.copy({
                'name': '%s - %s' % (main.name, label),
                'surveillance_parent_id': main.id,
                'surveillance_no': number,
                'md_sale_order_id': main.md_sale_order_id.id,
            })
            surveillance.write({
                'md_audit_type': audit_type,
                'md_audit_date_surveillance': self._surveillance_date(number),
            })
            body = _('%(label)s created, due on %(date)s.', label=label,
                     date=surveillance.md_audit_date_surveillance)
            main.message_post(body=body)
            surveillance.message_post(body=body)
        return {
            'type': 'ir.actions.act_window',
            'name': surveillance.name,
            'res_model': 'project.project',
            'res_id': surveillance.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
        }

    def action_open_surveillance_parent(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.surveillance_parent_id.name,
            'res_model': 'project.project',
            'res_id': self.surveillance_parent_id.id,
            'view_mode': 'form',
            'views': [(False, 'form')],
            'target': 'current',
        }
