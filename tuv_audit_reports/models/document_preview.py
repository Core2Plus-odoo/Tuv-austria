import os
import shutil
import subprocess
import tempfile

from odoo import _, models
from odoo.exceptions import UserError


class SaleDocumentPreview(models.TransientModel):
    """Preview Document of the project: the MDC / ATJF Word forms are shown as a PDF,
    converted with LibreOffice on the server (the download itself stays a .docx)."""

    _inherit = 'tuv.sale.document.preview'

    def _preview_pdf(self, report, record):
        if report.report_type != 'docx':
            return super()._preview_pdf(report, record)
        content, _filename = report._render_mdc_docx(record.ids)
        return _docx_to_pdf(content)


def _docx_to_pdf(content):
    office = shutil.which('soffice') or shutil.which('libreoffice')
    if not office:
        raise UserError(_('The Word form cannot be previewed: LibreOffice is not installed on '
                          'the server. Print it from the gear menu to download the .docx.'))
    with tempfile.TemporaryDirectory(prefix='tuv_preview_') as folder:
        source = os.path.join(folder, 'form.docx')
        with open(source, 'wb') as f:
            f.write(content)
        # own profile folder: works next to a LibreOffice already running on the server
        command = [office, '-env:UserInstallation=file://%s' % os.path.join(folder, 'profile'),
                   '--headless', '--convert-to', 'pdf', '--outdir', folder, source]
        try:
            subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=120, check=False)
        except subprocess.TimeoutExpired:
            raise UserError(_('The Word form took too long to convert for the preview.'))
        target = os.path.join(folder, 'form.pdf')
        if not os.path.exists(target):
            raise UserError(_('The Word form could not be converted for the preview.'))
        with open(target, 'rb') as f:
            return f.read()
