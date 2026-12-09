{
    'name': "TUV Austria Customization",

    'summary': "Custom changes to Sales, Contacts, Project and Inventory",

    'description': """
Custom Operations
==================
Centralized module for client-specific customizations across:
- Sales (sale.order)
- Contacts (res.partner)
- Project (project.project / project.task)
- Inventory (stock)
""",

    'author': "Core2Plus",
    'website': "https://www.core2plus.com",

    'category': 'Customizations',
    'version': '1.20',

    'depends': ['base', 'account', 'product', 'sale', 'sale_project', 'contacts', 'project', 'stock', 'hr'],

    'data': [
        'security/tuv_groups.xml',
        'security/ir.model.access.csv',
        'views/industry_ea_code_views.xml',
        'views/employment_type_views.xml',
        'views/certification_standard_views.xml',
        'views/auditor_category_views.xml',
        'views/service_category_views.xml',
        'views/unit_of_billing_views.xml',
        'views/res_partner_views.xml',
        'views/product_template_views.xml',
        'views/application_annex_views.xml',
        'data/application_annex_data.xml',
        'views/tuv_gst_views.xml',
        'data/tuv_gst_data.xml',
        'views/sale_order_views.xml',
        'views/account_move_views.xml',
        'views/project_views.xml',
        'views/project_task_mandays_views.xml',
        'views/audit_document_views.xml',
        'views/audit_execution_views.xml',
        'views/audit_report_views.xml',
        'views/audit_evidence_views.xml',
        'views/audit_nonconformity_views.xml',
        'views/technical_review_views.xml',
        'views/project_invoice_views.xml',
        'views/sales_tax_invoice_views.xml',
        'views/project_payment_views.xml',
        'views/certificate_views.xml',
        'views/certificate_dispatch_views.xml',
        'views/certificate_register_views.xml',
        'views/client_feedback_views.xml',
        'views/client_feedback_templates.xml',
        'views/auditor_performance_views.xml',
        'views/improvement_action_views.xml',
        'views/surveillance_reminder_views.xml',
        'views/certificate_notice_views.xml',
        'views/stock_views.xml',
        'data/ir_sequence_data.xml',
        'data/ir_ui_menu_data.xml',
        'data/ir_actions_report_data.xml',
        'data/project_stages.xml',
        'data/audit_document_data.xml',
        'data/mail_template_audit_plan.xml',
        'data/audit_clause_data.xml',
        'data/audit_nonconformity_data.xml',
        'data/technical_review_data.xml',
        'report/sale_order_application_form_report.xml',
        'report/sale_order_review_form_report.xml',
        'report/sale_order_proposal_report.xml',
        'report/account_move_commercial_invoice_report.xml',
        'report/sale_order_contract_body.xml',
        'report/sale_order_contract_tac_tah_report.xml',
        'report/sale_order_contract_pnac_report.xml',
        'report/project_task_mandays_report.xml',
        'report/project_atjf_report.xml',
        'report/project_audit_checklist_report.xml',
        'report/project_audit_report_report.xml',
        'report/technical_review_report.xml',
        'data/commercial_invoice_data.xml',
        'report/sales_tax_invoice_report.xml',
        'data/sales_tax_invoice_data.xml',
        'report/certificate_report.xml',
        'data/certificate_data.xml',
        'report/certificate_register_report.xml',
        'data/certificate_register_data.xml',
        'data/client_feedback_data.xml',
        'data/auditor_performance_data.xml',
        'data/improvement_action_data.xml',
        'data/surveillance_reminder_data.xml',
        'report/certificate_notice_report.xml',
        'data/certificate_notice_data.xml',
    ],

    'assets': {
        'web.assets_backend': [
            'tuv_austria_customization/static/src/scss/project_task_mandays.scss',
            'tuv_austria_customization/static/src/scss/home_menu_caption.scss',
            'tuv_austria_customization/static/src/scss/document_preview.scss',
        ],
    },

    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
