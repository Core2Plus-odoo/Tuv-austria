"""Audit Pack, Technical Review status and Certificate Status tabs of the project.

Minutes of Meeting 04.12 (R2 - R5), with the client's comments on them:

* Audit Pack: the auditor uploads the documents of this audit's pack (no fixed list per
  scheme) and ticks each one; on submit the Scheme / Operations users are notified, and a
  pack still open after its deadline raises a pending reminder every day.
* Technical Review: Initial Review > Finding Close > Review Completed > Certificate
  Decision Date, each with a date, remarks and attachments. Review Completed is approved by
  the responsible user and checked (completeness and payment) before the decision date can
  be entered; entering it sets the status to Certificate Issued.
* Certificate Status: the certificate received from the International Office (two
  formats), its preview, its print status, issued (from the decision date) and dispatch.
"""
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

TR_STATUS = [
    ('not_started', 'Not Started'),
    ('initial_review', 'Initial Review'),
    ('finding_close', 'Finding Close'),
    ('review_completed', 'Review Completed'),
    ('review_approved', 'Review Approved'),
    ('final_check', 'Final Check Done'),
    ('certificate_issued', 'Certificate Issued'),
]

DISPATCH_METHODS = [
    ('courier', 'Courier'),
    ('email', 'Email'),
    ('by_hand', 'By Hand'),
]

# Project fields the people of these tabs fill in. Auditors, technical reviewers and the
# final check are project users, who may read a project but not write on it: these fields
# alone they may still save (see write()).
WORKFLOW_FIELDS = {
    'audit_pack_line_ids', 'audit_pack_deadline', 'audit_pack_notes',
    'tr_initial_date', 'tr_initial_note', 'tr_initial_attachment_ids',
    'tr_finding_close_date', 'tr_finding_close_note', 'tr_finding_close_attachment_ids',
    'tr_review_completed_date', 'tr_review_completed_note', 'tr_review_completed_attachment_ids',
    'tr_check_complete', 'tr_check_payment', 'tr_final_check_note',
    'tr_certificate_decision_date', 'tr_certificate_decision_note',
    'tr_certificate_decision_attachment_ids', 'tr_issue_new_certificate',
    'cs_received_date', 'cs_file_1', 'cs_file_1_name', 'cs_file_2', 'cs_file_2_name',
    'cs_dispatch_method', 'cs_dispatch_date', 'cs_recipient', 'cs_courier_company',
    'cs_tracking_number', 'cs_email_account', 'cs_email_to', 'cs_dispatch_note',
}


class AuditPackLine(models.Model):
    """One document of the audit pack the auditor uploads after the audit."""

    _name = 'tuv.audit.pack.line'
    _description = 'Audit Pack Document'
    _order = 'sequence, id'

    project_id = fields.Many2one('project.project', required=True, ondelete='cascade', index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(string='Document Name', required=True,
                       help='The name of the document, e.g. Audit Plan, Attendance Sheet.')
    file = fields.Binary(string='Attachment', attachment=True)
    file_name = fields.Char(string='File Name')
    confirmed = fields.Boolean(string='Attached',
                               help='Tick to confirm the right document is attached.')
    uploaded_by = fields.Many2one('res.users', string='Uploaded By', readonly=True)
    uploaded_on = fields.Datetime(string='Uploaded On', readonly=True)
    notes = fields.Char(string='Remarks')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('file'):
                vals.update(uploaded_by=self.env.uid, uploaded_on=fields.Datetime.now())
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('file'):
            vals = dict(vals, uploaded_by=self.env.uid, uploaded_on=fields.Datetime.now())
        return super().write(vals)


class ProjectProject(models.Model):
    _inherit = 'project.project'

    # ------------------------------------------------------------------
    # Audit Pack (R2, R3)
    # ------------------------------------------------------------------
    audit_pack_line_ids = fields.One2many('tuv.audit.pack.line', 'project_id', string='Audit Pack', copy=False)
    audit_pack_deadline = fields.Date(
        string='Audit Pack Deadline', tracking=True,
        compute='_compute_audit_pack_deadline', store=True, readonly=False,
        help='Audit date St.1 (Mandays Calculation / ATJF tab) + 5 days; it can still be '
             'changed by hand. The auditor has to submit the audit pack by this date. If it '
             'is not submitted by then, a pending reminder goes out every day.', copy=False)
    audit_pack_state = fields.Selection([
        ('pending', 'Pending'),
        ('submitted', 'Submitted'),
    ], string='Audit Pack Status', default='pending', required=True, copy=False, tracking=True)
    audit_pack_submitted_by = fields.Many2one('res.users', string='Audit Pack Submitted By',
                                              readonly=True, copy=False)
    audit_pack_submitted_on = fields.Datetime(string='Audit Pack Submitted On', readonly=True, copy=False)
    audit_pack_overdue = fields.Boolean(string='Audit Pack Overdue', compute='_compute_audit_pack_overdue')
    audit_pack_notes = fields.Text(string='Audit Pack Remarks', copy=False)

    # ------------------------------------------------------------------
    # Technical Review status (R4)
    # ------------------------------------------------------------------
    tr_status = fields.Selection(TR_STATUS, string='Technical Review Status',
                                 compute='_compute_tr_status', store=True, tracking=True)
    tr_initial_date = fields.Date(string='Initial Review Date', copy=False)
    tr_initial_note = fields.Text(string='Initial Review Remarks', copy=False)
    tr_initial_attachment_ids = fields.Many2many(
        'ir.attachment', 'tuv_project_tr_initial_attachment_rel', 'project_id', 'attachment_id',
        string='Initial Review Attachments', copy=False)
    tr_finding_close_date = fields.Date(string='Finding Close Date', copy=False)
    tr_finding_close_note = fields.Text(string='Finding Close Remarks', copy=False)
    tr_finding_close_attachment_ids = fields.Many2many(
        'ir.attachment', 'tuv_project_tr_finding_attachment_rel', 'project_id', 'attachment_id',
        string='Finding Close Attachments', copy=False)
    tr_review_completed_date = fields.Date(string='Review Completed Date', copy=False)
    tr_review_completed_note = fields.Text(string='Review Completed Remarks', copy=False)
    tr_review_completed_attachment_ids = fields.Many2many(
        'ir.attachment', 'tuv_project_tr_completed_attachment_rel', 'project_id', 'attachment_id',
        string='Review Completed Attachments', copy=False)
    tr_review_approved_by = fields.Many2one('res.users', string='Technical Review Approved By', readonly=True, copy=False)
    tr_review_approved_on = fields.Datetime(string='Technical Review Approved On', readonly=True, copy=False)
    tr_check_complete = fields.Boolean(string='All Documents / Records Complete', copy=False)
    tr_check_payment = fields.Boolean(string='Payment Clear', copy=False)
    tr_final_check_note = fields.Text(string='Final Check Remarks', copy=False)
    tr_final_check_by = fields.Many2one('res.users', string='Final Check By', readonly=True, copy=False)
    tr_final_check_on = fields.Datetime(string='Final Check On', readonly=True, copy=False)
    tr_certificate_decision_date = fields.Date(string='Certificate Decision Date', tracking=True, copy=False)
    tr_certificate_decision_note = fields.Text(string='Certificate Decision Remarks', copy=False)
    tr_certificate_decision_attachment_ids = fields.Many2many(
        'ir.attachment', 'tuv_project_tr_decision_attachment_rel', 'project_id', 'attachment_id',
        string='Certificate Decision Attachments', copy=False)
    # 1st / 2nd Surveillance only: the certificate decision and the Certificate Status tab
    # are used only when a new certificate has to be issued for this surveillance
    tr_issue_new_certificate = fields.Boolean(string='Need to Issue New Certificate', copy=False)

    # ------------------------------------------------------------------
    # Certificate Status (R5)
    # ------------------------------------------------------------------
    cs_received_date = fields.Date(string='Received From International Office On', copy=False)
    cs_file_1 = fields.Binary(string='Certificate - Format 1', attachment=True, copy=False)
    cs_file_1_name = fields.Char(string='Certificate - Format 1 File Name', copy=False)
    cs_file_2 = fields.Binary(string='Certificate - Format 2', attachment=True, copy=False)
    cs_file_2_name = fields.Char(string='Certificate - Format 2 File Name', copy=False)
    cs_issue_status = fields.Selection([
        ('pending', 'Pending'),
        ('issued', 'Issued'),
    ], string='Certificate Issue Status', compute='_compute_cs_issue_status', store=True)
    cs_print_status = fields.Selection([
        ('not_printed', 'Not Printed'),
        ('printed', 'Printed'),
    ], string='Print Status', default='not_printed', required=True, copy=False, tracking=True)
    cs_printed_by = fields.Many2one('res.users', string='Printed By', readonly=True, copy=False)
    cs_printed_on = fields.Datetime(string='Printed On', readonly=True, copy=False)
    cs_dispatch_method = fields.Selection(DISPATCH_METHODS, string='Dispatched By', copy=False)
    cs_dispatch_date = fields.Date(string='Dispatch Date', copy=False)
    cs_recipient = fields.Char(string='Recipient', copy=False)
    cs_courier_company = fields.Char(string='Courier Company', copy=False)
    cs_tracking_number = fields.Char(string='Tracking Number', copy=False)
    cs_email_account = fields.Char(string='Sent From (Email Account)', copy=False)
    cs_email_to = fields.Char(string='Sent To (Email)', copy=False)
    cs_dispatch_note = fields.Char(string='Dispatch Remarks', copy=False)

    # ------------------------------------------------------------------
    # Saving by project users
    # ------------------------------------------------------------------
    def write(self, vals):
        # A project user (auditor, technical reviewer, final check) cannot write on a
        # project. The fields of these tabs he may still save, nothing else.
        if (vals and set(vals) <= WORKFLOW_FIELDS and not self.env.su
                and self.env.user._is_internal()
                and not self.env['project.project'].has_access('write')):
            self.check_access('read')
            return super(ProjectProject, self.sudo()).write(vals)
        return super().write(vals)

    # ------------------------------------------------------------------
    # Audit Pack
    # ------------------------------------------------------------------
    @api.depends('md_audit_date_st1', 'md_audit_date_surveillance', 'surveillance_no')
    def _compute_audit_pack_deadline(self):
        for project in self:
            # a surveillance counts from its own audit date, the main audit from St.1
            audit_date = (project.md_audit_date_surveillance if project.surveillance_no
                          else project.md_audit_date_st1)
            if audit_date:
                project.audit_pack_deadline = audit_date + timedelta(days=5)
            else:
                project.audit_pack_deadline = project.audit_pack_deadline

    @api.depends('audit_pack_state', 'audit_pack_deadline')
    def _compute_audit_pack_overdue(self):
        today = fields.Date.context_today(self)
        for project in self:
            project.audit_pack_overdue = bool(project.audit_pack_state == 'pending'
                                              and project.audit_pack_deadline
                                              and project.audit_pack_deadline < today)

    def _scheme_operations_users(self):
        group = self.env.ref('tuv_audit_reports.group_scheme_operations', raise_if_not_found=False)
        if not group:
            return self.env['res.users']
        return self.env['res.users'].sudo().search([('all_group_ids', 'in', group.id), ('share', '=', False)])

    def _auditor_users(self):
        """The Odoo users of the project's lead auditor (the auditor is a contact)."""
        self.ensure_one()
        partners = self.auditor_id
        if not partners:
            return self.env['res.users']
        return self.env['res.users'].sudo().search([('partner_id', 'in', partners.ids), ('share', '=', False)])

    def _notify_popup(self, users, title, message, notif_type='info'):
        """A sticky pop-up on the screen of every user given, if he is logged in."""
        for user in users:
            user._bus_send('simple_notification', {
                'type': notif_type, 'title': title, 'message': message, 'sticky': True,
            })

    def action_submit_audit_pack(self):
        self.ensure_one()
        if self.audit_pack_state == 'submitted':
            raise UserError(_('The audit pack is already submitted.'))
        lines = self.audit_pack_line_ids
        if not lines:
            raise UserError(_('Add the documents of the audit pack first.'))
        missing_file = lines.filtered(lambda l: not l.file)
        if missing_file:
            raise UserError(_('Attach these documents first:\n- %s',
                              '\n- '.join(missing_file.mapped('name'))))
        project = self.sudo()
        project.write({'audit_pack_state': 'submitted', 'audit_pack_submitted_by': self.env.uid,
                       'audit_pack_submitted_on': fields.Datetime.now()})
        # close the pending reminders of the pack
        pending = _('Audit Pack pending')
        project.activity_ids.filtered(
            lambda a: a.summary and a.summary.startswith(pending)).action_feedback(
            feedback=_('Audit pack submitted.'))
        users = self._scheme_operations_users()
        body = _('Audit pack submitted by %(user)s: %(count)s document(s) - %(names)s.',
                 user=self.env.user.name, count=len(lines), names=', '.join(lines.mapped('name')))
        project.message_post(body=body, partner_ids=users.partner_id.ids,
                             message_type='comment', subtype_xmlid='mail.mt_comment')
        for user in users:
            project.activity_schedule('mail.mail_activity_data_todo', user_id=user.id,
                                      summary=_('Audit Pack uploaded - review it'),
                                      note=body)
        self._notify_popup(users, _('Audit Pack uploaded'),
                           _('%(project)s: %(body)s', project=self.display_name, body=body), 'success')
        return {
            'type': 'ir.actions.client', 'tag': 'display_notification',
            'params': {'type': 'success', 'message': _('Audit pack submitted, Scheme / Operations notified.'),
                       'next': {'type': 'ir.actions.client', 'tag': 'soft_reload'}},
        }

    def action_reopen_audit_pack(self):
        self.ensure_one()
        user = self.env.user
        if not (user.has_group('tuv_audit_reports.group_scheme_operations')
                or user.has_group('tuv_austria_customization.group_planning_team')):
            raise UserError(_('Only Scheme / Operations or the Planning Team can reopen the audit pack.'))
        self.sudo().write({'audit_pack_state': 'pending'})
        self.sudo().message_post(body=_('Audit pack reopened by %s.', user.name))
        return True

    @api.model
    def _cron_audit_pack_pending(self):
        """Every day: a pack not submitted by its deadline gets a pending reminder for the
        auditor and Scheme / Operations (one open reminder per person)."""
        today = fields.Date.context_today(self)
        projects = self.sudo().search([('audit_pack_state', '=', 'pending'),
                                       ('audit_pack_deadline', '!=', False),
                                       ('audit_pack_deadline', '<', today)])
        ops_users = self._scheme_operations_users()
        summary = _('Audit Pack pending')
        for project in projects:
            users = project._auditor_users() | ops_users
            if not users:
                continue
            open_for = project.activity_ids.filtered(
                lambda a: a.summary and a.summary.startswith(summary)).user_id
            days = (today - project.audit_pack_deadline).days
            note = _('The audit pack of %(project)s was due on %(date)s (%(days)s day(s) late).',
                     project=project.display_name, date=project.audit_pack_deadline, days=days)
            for user in users - open_for:
                project.activity_schedule('mail.mail_activity_data_todo', user_id=user.id,
                                          summary=summary, note=note,
                                          date_deadline=today)
            project._notify_popup(users, summary, note, 'warning')

    # ------------------------------------------------------------------
    # Technical Review status
    # ------------------------------------------------------------------
    @api.depends('tr_initial_date', 'tr_finding_close_date', 'tr_review_completed_date',
                 'tr_review_approved_on', 'tr_final_check_on', 'tr_certificate_decision_date')
    def _compute_tr_status(self):
        for project in self:
            if project.tr_certificate_decision_date:
                status = 'certificate_issued'
            elif project.tr_final_check_on:
                status = 'final_check'
            elif project.tr_review_approved_on:
                status = 'review_approved'
            elif project.tr_review_completed_date:
                status = 'review_completed'
            elif project.tr_finding_close_date:
                status = 'finding_close'
            elif project.tr_initial_date:
                status = 'initial_review'
            else:
                status = 'not_started'
            project.tr_status = status

    @api.constrains('tr_initial_date', 'tr_finding_close_date', 'tr_review_completed_date',
                    'tr_certificate_decision_date', 'tr_issue_new_certificate')
    def _check_tr_order(self):
        steps = [
            ('tr_initial_date', _('Initial Review')),
            ('tr_finding_close_date', _('Finding Close')),
            ('tr_review_completed_date', _('Review Completed')),
        ]
        for project in self:
            previous = None
            for field, label in steps:
                value = project[field]
                if value and previous and not project[previous[0]]:
                    raise ValidationError(_('Enter the %(before)s date before the %(step)s date.',
                                            before=previous[1], step=label))
                if value and previous and project[previous[0]] and value < project[previous[0]]:
                    raise ValidationError(_('The %(step)s date cannot be before the %(before)s date.',
                                            step=label, before=previous[1]))
                previous = (field, label)
            if project.tr_certificate_decision_date and not project.tr_final_check_on:
                raise ValidationError(_(
                    'The Certificate Decision Date can only be entered once the review is approved '
                    'and the final check (completeness and payment) is done.'))
            if (project.surveillance_no and project.tr_certificate_decision_date
                    and not project.tr_issue_new_certificate):
                raise ValidationError(_(
                    'Tick "Need to Issue New Certificate" to enter the Certificate Decision Date of a '
                    'surveillance (or remove the date before unticking it).'))

    def action_tr_approve_review(self):
        """The responsible user approves the completed review: only then it moves on."""
        self.ensure_one()
        user = self.env.user
        if not (user.has_group('tuv_austria_customization.group_planning_team')
                or user.has_group('tuv_audit_reports.group_scheme_operations')):
            raise UserError(_('Only the Planning Team or Scheme / Operations can approve the review.'))
        if not self.tr_review_completed_date:
            raise UserError(_('Enter the Review Completed date first.'))
        if self.tr_review_approved_on:
            raise UserError(_('The review is already approved.'))
        project = self.sudo()
        project.write({'tr_review_approved_by': user.id, 'tr_review_approved_on': fields.Datetime.now()})
        project.message_post(body=_('Technical review approved by %s. Waiting for the final check '
                                    '(completeness and payment).', user.name))
        group = self.env.ref('tuv_audit_reports.group_final_check', raise_if_not_found=False)
        checkers = self.env['res.users'].sudo().search(
            [('all_group_ids', 'in', group.id), ('share', '=', False)]) if group else self.env['res.users']
        for checker in checkers:
            project.activity_schedule('mail.mail_activity_data_todo', user_id=checker.id,
                                      summary=_('Final check before certificate: completeness and payment'))
        self._notify_popup(checkers, _('Final check needed'),
                           _('%s: the technical review is approved, check completeness and payment.',
                             self.display_name))
        return True

    def action_tr_final_check(self):
        """Last check before the certificate decision: everything complete and paid."""
        self.ensure_one()
        user = self.env.user
        if not user.has_group('tuv_audit_reports.group_final_check'):
            raise UserError(_('Only a user with the Final Check right can confirm this.'))
        if not self.tr_review_approved_on:
            raise UserError(_('The review has to be approved first.'))
        if not (self.tr_check_complete and self.tr_check_payment):
            raise UserError(_('Tick "All Documents / Records Complete" and "Payment Clear" first.'))
        project = self.sudo()
        project.write({'tr_final_check_by': user.id, 'tr_final_check_on': fields.Datetime.now()})
        summary = _('Final check before certificate: completeness and payment')
        project.activity_ids.filtered(
            lambda a: a.user_id == user and a.summary == summary
        ).action_feedback(feedback=_('Final check done.'))
        project.message_post(body=_('Final check done by %s: records complete and payment clear. '
                                    'The Certificate Decision Date can now be entered.', user.name))
        return True

    def action_tr_reset_approval(self):
        """Undo the approval and final check, e.g. when something has to be corrected."""
        self.ensure_one()
        user = self.env.user
        if not user.has_group('tuv_audit_reports.group_scheme_operations'):
            raise UserError(_('Only Scheme / Operations can reset the approval.'))
        if self.tr_certificate_decision_date:
            raise UserError(_('Remove the Certificate Decision Date first.'))
        self.sudo().write({'tr_review_approved_by': False, 'tr_review_approved_on': False,
                           'tr_final_check_by': False, 'tr_final_check_on': False})
        self.sudo().message_post(body=_('Technical review approval and final check reset by %s.', user.name))
        return True

    # ------------------------------------------------------------------
    # Certificate Status
    # ------------------------------------------------------------------
    @api.depends('tr_certificate_decision_date')
    def _compute_cs_issue_status(self):
        for project in self:
            project.cs_issue_status = 'issued' if project.tr_certificate_decision_date else 'pending'

    def _cs_file_url(self, field, download=False):
        self.ensure_one()
        name = self[field + '_name'] or 'certificate'
        url = '/web/content/project.project/%s/%s/%s' % (self.id, field, name)
        return url + ('?download=true' if download else '')

    def action_cs_preview(self):
        self.ensure_one()
        field = self.env.context.get('cs_field', 'cs_file_1')
        if not self[field]:
            raise UserError(_('Attach the certificate first.'))
        return {'type': 'ir.actions.act_url', 'target': 'new', 'url': self._cs_file_url(field)}

    def action_cs_print(self):
        """Open the certificate to print it, and mark it Printed."""
        self.ensure_one()
        field = self.env.context.get('cs_field', 'cs_file_1')
        if not self[field]:
            raise UserError(_('Attach the certificate first.'))
        self.sudo().write({'cs_print_status': 'printed', 'cs_printed_by': self.env.uid,
                           'cs_printed_on': fields.Datetime.now()})
        self.sudo().message_post(body=_('Certificate (%(file)s) printed by %(user)s.',
                                        file=self[field + '_name'] or '', user=self.env.user.name))
        return {'type': 'ir.actions.act_url', 'target': 'new', 'url': self._cs_file_url(field)}
