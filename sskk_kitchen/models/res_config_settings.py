from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    sskk_kitchen_name = fields.Char(
        string='Kitchen Name', config_parameter='sskk.kitchen_name',
        help='Shown in the page header. Defaults to your company name.')
    sskk_tagline = fields.Char(
        string='Tagline', config_parameter='sskk.tagline',
        help='Short line shown under the kitchen name on the ordering page.')
    sskk_address = fields.Char(
        string='Kitchen Address', config_parameter='sskk.address')
    sskk_phone = fields.Char(
        string='Contact Phone', config_parameter='sskk.phone')
    sskk_gst_rate = fields.Float(
        string='GST Rate (%)', config_parameter='sskk.gst_rate', default=5.0,
        help='Tax percentage added to the item subtotal.')
    sskk_delivery_charge = fields.Float(
        string='Delivery Charge (₹)', config_parameter='sskk.delivery_charge', default=40.0,
        help='Flat delivery charge added to every order.')
    sskk_upi_id = fields.Char(
        string='UPI ID', config_parameter='sskk.upi_id',
        help='Your UPI ID (VPA), e.g. mykitchen@okbank. Customers pay to this ID by scanning the QR code.')
    sskk_payee_name = fields.Char(
        string='Payee Name', config_parameter='sskk.payee_name',
        help='Name shown in the customer\'s UPI app while paying.')
    sskk_self_confirm_payment = fields.Boolean(
        string='Customer Confirms Payment', config_parameter='sskk.self_confirm_payment', default=True,
        help='If enabled, the order is placed as soon as the customer taps "I have completed the payment". '
             'Disable it to let only kitchen staff confirm payment from the Orders screen.')
    sskk_demo_mode = fields.Boolean(
        string='Demo Mode', config_parameter='sskk.demo_mode',
        help='Automatically moves paid orders through Preparing, Out for Delivery and Delivered, '
             'so you can try the tracking screen without kitchen staff. Keep disabled in production.')
    sskk_demo_step_seconds = fields.Integer(
        string='Demo Step (seconds)', config_parameter='sskk.demo_step_seconds', default=8)
