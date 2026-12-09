from odoo import _, api, fields, models
from odoo.exceptions import UserError

# Document types during which a sent proposal stays locked (it turns into the contract)
LOCKED_DOCUMENT_TYPES = ('proposal_form', 'contract_form', 'pnac_contract')
# Form fields that stay editable on a locked order: the step itself and the lock's own fields
LOCK_FREE_FIELDS = {
    'document_type', 'proposal_locked', 'proposal_sent', 'proposal_sent_on',
    'edit_request_state', 'edit_requested_by', 'edit_request_reason',
}


class SaleOrder(models.Model):
    """Once the proposal is sent to the client, the order is locked: any change while it
    is turned into the contract (price, standard, anything) needs an approval.

    Sales clicks "Request Edit"; the users of the "Proposal Edit Approver" group get an
    activity; their approval opens the order until the user clicks "Lock Again"."""

    _inherit = 'sale.order'

    proposal_sent = fields.Boolean(string='Proposal Sent to Client', copy=False, tracking=True)
    proposal_sent_on = fields.Datetime(string='Proposal Sent On', copy=False, readonly=True)
    edit_request_state = fields.Selection([
        ('none', 'Locked'),
        ('requested', 'Edit Requested'),
        ('approved', 'Edit Approved'),
    ], string='Edit Approval', default='none', required=True, copy=False, tracking=True)
    edit_requested_by = fields.Many2one('res.users', string='Edit Requested By', copy=False,
                                        readonly=True)
    edit_request_reason = fields.Text(string='Reason for the Change', copy=False)
    proposal_locked = fields.Boolean(compute='_compute_proposal_locked')

    @api.depends('proposal_sent', 'document_type', 'edit_request_state')
    def _compute_proposal_locked(self):
        for order in self:
            order.proposal_locked = (order.proposal_sent
                                     and order.document_type in LOCKED_DOCUMENT_TYPES
                                     and order.edit_request_state != 'approved')

    # ------------------------------------------------------------------
    # The proposal goes to the client
    # ------------------------------------------------------------------
    def action_mark_proposal_sent(self):
        for order in self:
            if order.document_type != 'proposal_form':
                raise UserError(_('Only a proposal can be marked as sent to the client.'))
        self.write({'proposal_sent': True, 'proposal_sent_on': fields.Datetime.now(),
                    'edit_request_state': 'none'})
        for order in self:
            order.message_post(body=_('Proposal sent to the client: the order is locked. Changes '
                                      'now need an approval (Request Edit).'),
                               subtype_xmlid='mail.mt_note')
        return True

    def write(self, vals):
        # turning the proposal into a contract (ESYD/Austrian or PNAC) locks it too
        to_lock = self.browse()
        if vals.get('document_type') in ('contract_form', 'pnac_contract'):
            to_lock = self.filtered(lambda o: o.document_type not in ('contract_form', 'pnac_contract')
                                    and (not o.proposal_sent or o.edit_request_state == 'approved'))
        res = super().write(vals)
        if to_lock:
            super(SaleOrder, to_lock).write({
                'proposal_sent': True,
                'edit_request_state': 'none',
            })
            for order in to_lock:
                if not order.proposal_sent_on:
                    super(SaleOrder, order).write({'proposal_sent_on': fields.Datetime.now()})
                order.message_post(body=_('Proposal turned into the contract: the order is locked. '
                                          'Changes now need an approval (Request Edit).'),
                                   subtype_xmlid='mail.mt_note')
        return res

    def message_post(self, **kwargs):
        # a proposal e-mailed from the order (Send by Email) counts as sent too
        if self.env.context.get('mark_so_as_sent'):
            self.filtered(lambda o: o.document_type == 'proposal_form' and not o.proposal_sent).write(
                {'proposal_sent': True, 'proposal_sent_on': fields.Datetime.now()})
        return super().message_post(**kwargs)

    # ------------------------------------------------------------------
    # Request / approve / reject
    # ------------------------------------------------------------------
    def _edit_approvers(self):
        group = self.env.ref('tuv_austria_customization.group_proposal_edit_approver')
        return group.sudo().user_ids.filtered(lambda u: u.active and not u.share)

    def action_request_edit(self):
        """Request Edit button: a popup asks what has to change and why."""
        self.ensure_one()
        if not self._edit_approvers():
            raise UserError(_('Nobody can approve the edit yet: give a user the group '
                              '"Proposal Edit Approver" (Settings > Users).'))
        return {
            'type': 'ir.actions.act_window',
            'name': _('Request Edit'),
            'res_model': 'tuv.edit.request.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_order_id': self.id},
        }

    def _submit_edit_request(self, reason):
        approvers = self._edit_approvers()
        if not approvers:
            raise UserError(_('Nobody can approve the edit yet: give a user the group '
                              '"Proposal Edit Approver" (Settings > Users).'))
        activity_type = self.env.ref('mail.mail_activity_data_todo')
        for order in self:
            if not order.proposal_locked:
                continue
            order.write({'edit_request_state': 'requested', 'edit_requested_by': self.env.user.id,
                         'edit_request_reason': reason})
            for approver in approvers:
                order.sudo().activity_schedule(
                    activity_type_id=activity_type.id, user_id=approver.id,
                    summary=_('Approve edit of %s', order.name),
                    note=_('%(user)s asks to edit the sent proposal %(order)s.<br/>Reason: %(reason)s',
                           user=self.env.user.name, order=order.name, reason=reason))
            order.message_post(body=_('Edit requested by %(user)s. Reason: %(reason)s',
                                      user=self.env.user.name, reason=reason),
                               subtype_xmlid='mail.mt_note')
        return True

    def _check_edit_approver(self):
        if not (self.env.user.has_group('tuv_austria_customization.group_proposal_edit_approver')
                or self.env.is_superuser()):
            raise UserError(_('Only a Proposal Edit Approver can answer an edit request.'))

    def _close_edit_request(self, approved):
        activity_type = self.env.ref('mail.mail_activity_data_todo')
        for order in self:
            activities = order.sudo().activity_ids.filtered(
                lambda a: a.activity_type_id == activity_type
                and (a.summary or '').startswith(_('Approve edit of')))
            requester = order.edit_requested_by
            if approved:
                activities.action_feedback(feedback=_('Edit approved by %s', self.env.user.name))
                body = _('Edit approved by %s: the order can be changed; click "Lock Again" '
                         'when the changes are done.', self.env.user.name)
            else:
                activities.action_feedback(feedback=_('Edit rejected by %s', self.env.user.name))
                body = _('Edit request rejected by %s: the order stays locked.', self.env.user.name)
            order.write({'edit_request_state': 'approved' if approved else 'none'})
            # the requester gets the answer in his inbox
            order.message_post(body=body, partner_ids=requester.partner_id.ids,
                               subtype_xmlid='mail.mt_comment')

    def action_approve_edit(self):
        self._check_edit_approver()
        self.filtered(lambda o: o.edit_request_state == 'requested')._close_edit_request(True)
        return True

    def action_reject_edit(self):
        self._check_edit_approver()
        self.filtered(lambda o: o.edit_request_state == 'requested')._close_edit_request(False)
        return True

    # ------------------------------------------------------------------
    # The lock itself: the form's Save goes through web_save
    # ------------------------------------------------------------------
    def web_save(self, vals, specification, next_id=None):
        # an approved order stays open (several saves) until the user clicks Lock Again
        changed = set(vals) - LOCK_FREE_FIELDS
        if changed and self:
            locked = self.filtered('proposal_locked')
            if locked:
                raise UserError(_(
                    'The proposal of %s was already sent to the client: it cannot be changed '
                    'without approval. Click "Request Edit" and wait for the approver.',
                    ', '.join(locked.mapped('name'))))
        return super().web_save(vals, specification, next_id=next_id)

    def action_lock_again(self):
        """Lock Again button: the approved changes are done, close the order again."""
        orders = self.filtered(lambda o: o.proposal_sent and o.edit_request_state == 'approved')
        orders.write({'edit_request_state': 'none', 'edit_request_reason': False})
        for order in orders:
            order.message_post(body=_('Changes done by %s; the order is locked again.',
                                      self.env.user.name),
                               subtype_xmlid='mail.mt_note')
        return True

    # ------------------------------------------------------------------
    # Every field of the form read-only while locked
    # ------------------------------------------------------------------
    @api.model
    def _get_view(self, view_id=None, view_type='form', **options):
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type == 'form':
            for node in arch.xpath('//sheet//field'):
                name = node.get('name')
                if name in LOCK_FREE_FIELDS or name not in self._fields:
                    continue
                # fields inside a sub-list follow their parent field; smart buttons only
                # show figures
                if any(parent.tag in ('field', 'button') for parent in node.iterancestors()):
                    continue
                readonly = node.get('readonly')
                if readonly in ('1', 'True', 'true'):
                    continue
                # read-only fields (totals, computed figures) stay as they are, unless the
                # view itself makes them editable
                if self._fields[name].readonly and readonly not in ('0', 'False', 'false'):
                    continue
                node.set('readonly', '(%s) or proposal_locked' % readonly if readonly
                         else 'proposal_locked')
        return arch, view


class TuvEditRequestWizard(models.TransientModel):
    """Popup of the Request Edit button: what has to change on the sent proposal, and why."""

    _name = 'tuv.edit.request.wizard'
    _description = 'Request Edit of a Sent Proposal'

    order_id = fields.Many2one('sale.order', string='Order', required=True, readonly=True)
    reason = fields.Text(string='Reason for the Change', required=True,
                         help='e.g. the client asked for a lower price / another standard.')

    def action_send_request(self):
        self.ensure_one()
        self.order_id._submit_edit_request(self.reason)
        return {'type': 'ir.actions.act_window_close'}
