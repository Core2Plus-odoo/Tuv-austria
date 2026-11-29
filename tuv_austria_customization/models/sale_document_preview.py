import base64

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleDocumentPreview(models.TransientModel):
    """The popup of the Preview Document buttons: the tab's document as a PDF, shown in a
    dialog over the sale order or the project (closed with its X / Close button, the record
    stays open). On a project the user picks which of its printable documents to see."""

    _name = 'tuv.sale.document.preview'
    _description = 'Sale Order Document Preview'

    order_id = fields.Many2one('sale.order', string='Order', readonly=True)
    project_id = fields.Many2one('project.project', string='Project', readonly=True)
    # the documents that can be picked (the project's Print menu entries) and the one shown
    report_ids = fields.Many2many('ir.actions.report', string='Documents')
    report_id = fields.Many2one('ir.actions.report', string='Document to Preview',
                                domain="[('id', 'in', report_ids)]")
    name = fields.Char(string='Document', compute='_compute_pdf', store=True, readonly=False)
    pdf = fields.Binary(string='Preview', compute='_compute_pdf', store=True, readonly=False,
                        attachment=False)
    pdf_name = fields.Char(compute='_compute_pdf', store=True, readonly=False)
    # for the buttons of the popup: which forms can be picked, and which one is shown
    report_keys = fields.Char(compute='_compute_report_keys')
    current_key = fields.Char(compute='_compute_report_keys')

    @api.depends('report_ids', 'report_id')
    def _compute_report_keys(self):
        for preview in self:
            preview.report_keys = ','.join(preview.report_ids.mapped('report_name'))
            preview.current_key = preview.report_id.report_name or ''

    def action_show_report(self):
        """A document button of the popup: open the preview of that document instead (a new
        popup, as the PDF viewer keeps showing the file it was opened with)."""
        self.ensure_one()
        report_name = self.env.context.get('preview_report_name')
        report = self.report_ids.filtered(lambda r: r.report_name == report_name)[:1]
        return self.project_id.with_context(preview_report_id=report.id).action_preview_document()

    @api.depends('report_id')
    def _compute_pdf(self):
        for preview in self:
            record = preview.project_id or preview.order_id
            report = preview.report_id
            if not report or not record:
                # sale order previews are created with their PDF already in
                preview.name = preview.name
                preview.pdf = preview.pdf
                preview.pdf_name = preview.pdf_name
                continue
            title = '%s - %s' % (report.name, record.name)
            preview.name = title
            preview.pdf = base64.b64encode(preview._preview_pdf(report, record))
            preview.pdf_name = '%s.pdf' % title

    def _preview_pdf(self, report, record):
        """The PDF of ``report`` for ``record``; other modules add other report types."""
        if report.report_type != 'qweb-pdf':
            raise UserError(_('"%s" cannot be previewed.', report.name))
        pdf, _report_type = self.env['ir.actions.report']._render_qweb_pdf(report, record.ids)
        return pdf


class ProjectProject(models.Model):
    _inherit = 'project.project'

    def _preview_reports(self):
        """The MDC / ATJF Word forms the Print (gear) menu shows for this project: the PNAC
        one, or the two ESYD ones, by the document type of its sale order. A project
        without any gets the Mandays Calculation & ATJF PDF instead."""
        reports = self.env['ir.actions.report'].search([
            ('model', '=', 'project.project'), ('binding_model_id', '!=', False),
            ('report_name', 'like', '.mdc_')], order='id')
        valid = reports.browse(reports.get_valid_action_reports('project.project', self.ids))
        return valid or self.env.ref('tuv_austria_customization.action_report_project_mandays')

    def action_preview_document(self):
        """Preview Document button of the project tabs: pick one of the project's MDC / ATJF
        forms (the first one is shown at once) and see it in a popup over the project."""
        self.ensure_one()
        reports = self._preview_reports()
        chosen = reports.filtered(lambda r: r.id == self.env.context.get('preview_report_id'))
        preview = self.env['tuv.sale.document.preview'].create({
            'project_id': self.id,
            'report_ids': [(6, 0, reports.ids)],
            'report_id': (chosen or reports[:1]).id,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Preview Document - %s', self.name),
            'res_model': 'tuv.sale.document.preview',
            'res_id': preview.id,
            'view_mode': 'form',
            'views': [(self.env.ref('tuv_austria_customization.tuv_sale_document_preview_view_form').id,
                       'form')],
            'target': 'new',
            'context': {'dialog_size': 'extra-large'},
        }
