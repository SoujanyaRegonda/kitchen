import logging
import re
import secrets
import time
from urllib.parse import quote

from odoo import fields, http
from odoo.exceptions import AccessDenied
from odoo.http import request
from odoo.tools import consteq

_logger = logging.getLogger(__name__)
STEPS = ['placed', 'preparing', 'out_for_delivery', 'delivered']
PHONE_RE = re.compile(r'^\d{10}$')
MAX_QTY = 999
MAX_LINES = 50


class SskkKitchenController(http.Controller):

    # ------------------------------------------------------------ helpers
    def _icp(self, key, default=''):
        return request.env['ir.config_parameter'].sudo().get_param(key, default)

    def _icp_bool(self, key, default=False):
        value = self._icp(key, '1' if default else '0')
        return str(value).strip().lower() in ('1', 'true', 'yes')

    def _icp_float(self, key, default):
        try:
            return float(self._icp(key, str(default)))
        except (TypeError, ValueError):
            return float(default)

    def _kitchen_name(self):
        name = self._icp('sskk.kitchen_name')
        if not name and request.website:
            name = request.website.company_id.name or request.website.name
        return name or 'Our Kitchen'

    def _settings(self):
        name = self._kitchen_name()
        initials = ''.join(w[0] for w in name.split()[:3] if w[:1].isalnum()).upper()
        return {
            'name': name,
            'initials': initials or 'K',
            'tagline': self._icp('sskk.tagline'),
            'address': self._icp('sskk.address'),
            'phone': self._icp('sskk.phone'),
            'gst': self._icp_float('sskk.gst_rate', 5),
            'delivery': self._icp_float('sskk.delivery_charge', 40),
        }

    def _get_order(self, ref, token):
        Order = request.env['sskk.order'].sudo()
        order = Order.search([('name', '=', ref or '')], limit=1)
        if not order or not token or not consteq(order.access_token or '', token):
            return Order
        return order

    def _upi_uri(self, order):
        pa = (self._icp('sskk.upi_id') or '').strip()
        pn = quote(self._icp('sskk.payee_name') or self._kitchen_name())
        return 'upi://pay?pa=%s&pn=%s&am=%.2f&cu=INR&tn=%s' % (
            pa, pn, order.grand_total, quote('Order ' + order.name))

    def _demo_advance(self, order):
        """Demo mode: auto-move Placed -> Delivered so the stepper can be seen
        without kitchen staff. Off by default; enable it in Settings > SSK Kitchen."""
        if order.payment_status != 'success' or not order.paid_date:
            return
        if not self._icp_bool('sskk.demo_mode'):
            return
        step = max(self._icp_float('sskk.demo_step_seconds', 8), 1.0)
        elapsed = (fields.Datetime.now() - order.paid_date).total_seconds()
        target = STEPS[min(int(elapsed // step), len(STEPS) - 1)]
        if order.order_status in STEPS and STEPS.index(target) > STEPS.index(order.order_status):
            order.order_status = target

    # --------------------------------------------------------------- page
    @http.route(['/sskk', '/sskk-kitchen'], type='http', auth='public', website=True, sitemap=True)
    def sskk_page(self, **kw):
        items = request.env['sskk.menu.item'].sudo().search([('is_published', '=', True)])
        columns = [
            items.filtered(lambda i: i.column == 'column_1'),
            items.filtered(lambda i: i.column == 'column_2'),
        ]
        return request.render('sskk_kitchen.sskk_page', {
            'columns': columns,
            'settings': self._settings(),
        })

    @http.route('/sskk/item/<int:item_id>/image', type='http', auth='public', methods=['GET'], sitemap=False)
    def item_image(self, item_id, **kw):
        item = request.env['sskk.menu.item'].sudo().browse(item_id).exists()
        if not item or not item.active or not item.is_published or not item.has_image:
            return request.not_found()
        stream = request.env['ir.binary'].sudo()._get_image_stream_from(item, 'image_512')
        return stream.get_response()

    # ------------------------------------------------- staff login (logo click)
    @http.route('/sskk/admin/login', type='json', auth='public', website=True)
    def admin_login(self, login='', password='', **kw):
        login = (login or '').strip()
        if not login or not password:
            return {'ok': False, 'error': 'Please enter your login and password.'}
        try:
            try:
                request.session.authenticate(request.db, {'type': 'password', 'login': login, 'password': password})
            except TypeError:  # older signature
                request.session.authenticate(request.db, login, password)
        except AccessDenied:
            time.sleep(1)  # slow down password guessing
            return {'ok': False, 'error': 'Wrong login or password.'}
        except Exception:
            _logger.exception('SSKK staff login failed unexpectedly')
            return {'ok': False, 'error': 'Could not sign in here. Please use the full login page.'}
        if not request.session.uid:  # password OK but a 2-factor step is still pending
            request.session.logout(keep_db=True)
            return {'ok': False, 'error': 'This account uses two-factor login. Please use the full login page below.'}
        user = request.env['res.users'].sudo().browse(request.session.uid)
        if not user.has_group('base.group_user'):
            request.session.logout(keep_db=True)
            return {'ok': False, 'error': 'This account does not have staff access.'}
        return {'ok': True, 'redirect': '/odoo'}

    # ------------------------------------------------- REST-style JSON API
    @http.route('/sskk/api/menu', type='http', auth='public', methods=['GET'], csrf=False)
    def api_menu(self, **kw):
        items = request.env['sskk.menu.item'].sudo().search([('is_published', '=', True)])
        return request.make_json_response([i.to_schema() for i in items])

    @http.route('/sskk/api/order/<string:ref>', type='http', auth='public', methods=['GET'], csrf=False)
    def api_order(self, ref, token=None, **kw):
        order = self._get_order(ref, token)
        if not order:
            return request.make_json_response({'error': 'Order not found'}, status=404)
        return request.make_json_response(order.to_payload())

    @http.route('/sskk/order/<string:ref>/qr', type='http', auth='public', methods=['GET'], sitemap=False)
    def order_qr(self, ref, token=None, **kw):
        """UPI payment QR drawn locally as SVG (no third-party QR service)."""
        order = self._get_order(ref, token)
        if not order:
            return request.not_found()
        from reportlab.graphics import renderSVG
        from reportlab.graphics.barcode.qr import QrCodeWidget
        from reportlab.graphics.shapes import Drawing, Rect
        from reportlab.lib import colors
        size = 240
        drawing = Drawing(size, size)
        drawing.add(Rect(0, 0, size, size, fillColor=colors.white, strokeColor=None))  # white background
        drawing.add(QrCodeWidget(self._upi_uri(order), barWidth=size, barHeight=size, barLevel='M'))
        svg = renderSVG.drawToString(drawing)
        return request.make_response(svg, headers=[
            ('Content-Type', 'image/svg+xml'),
            ('Cache-Control', 'private, no-store'),
        ])

    # ------------------------------------------------ order flow endpoints
    @http.route('/sskk/order/create', type='json', auth='public', website=True)
    def order_create(self, name='', phone='', address='', items=None, **kw):
        name = (name or '').strip()
        phone = (phone or '').strip()
        address = (address or '').strip()
        if not name or not address:
            return {'ok': False, 'error': 'Please enter your name and delivery address.'}
        if not PHONE_RE.match(phone):
            return {'ok': False, 'error': 'Phone number must be exactly 10 digits.'}
        if not items or not isinstance(items, list):
            return {'ok': False, 'error': 'Your cart is empty.'}
        if len(items) > MAX_LINES:
            return {'ok': False, 'error': 'Too many different items in one order.'}
        if not (self._icp('sskk.upi_id') or '').strip():
            return {'ok': False, 'error': 'Online ordering is not available right now. Please call the kitchen to order.'}
        name, address = name[:100], address[:500]

        gst = self._icp_float('sskk.gst_rate', 5)
        delivery = self._icp_float('sskk.delivery_charge', 40)
        Menu = request.env['sskk.menu.item'].sudo()

        lines, sub_total = [], 0.0
        for it in items:
            try:
                item = Menu.browse(int(it.get('id'))).exists()
                qty = int(it.get('qty'))
            except (TypeError, ValueError):
                return {'ok': False, 'error': 'Invalid cart data.'}
            if not item or not item.active or not item.is_published or qty <= 0:
                continue
            if qty > MAX_QTY:
                return {'ok': False, 'error': 'Quantity for %s is too large.' % item.name}
            if qty < item.min_qty:
                return {'ok': False, 'error': '%s requires a minimum quantity of %d.' % (item.name, item.min_qty)}
            total = round(item.price * qty, 2)
            sub_total += total
            lines.append((0, 0, {
                'item_id': item.id,
                'item_code': item.code or 'ITEM_%02d' % item.id,
                'name': item.name, 'price': item.price,
                'order_qty': qty, 'total': total,
            }))
        if not lines:
            return {'ok': False, 'error': 'Your cart is empty.'}

        tax = round(sub_total * gst / 100.0, 2)
        order = request.env['sskk.order'].sudo().create({
            'customer_name': name, 'customer_phone': phone, 'customer_address': address,
            'line_ids': lines,
            'sub_total': round(sub_total, 2), 'tax_amount': tax,
            'delivery_charge': delivery,
            'grand_total': round(sub_total + tax + delivery, 2),
            'access_token': secrets.token_urlsafe(16),
        })
        uri = self._upi_uri(order)
        return {
            'ok': True,
            'order_id': order.name,
            'token': order.access_token,
            'grand_total': order.grand_total,
            'upi_uri': uri,
            'qr_url': '/sskk/order/%s/qr?token=%s' % (order.name, order.access_token),
        }

    @http.route('/sskk/order/pay', type='json', auth='public', website=True)
    def order_pay(self, order=None, token=None, **kw):
        rec = self._get_order(order, token)
        if not rec:
            return {'ok': False, 'error': 'Order not found.'}
        # Payment is confirmed either by the customer's "I have completed the
        # payment" click (setting enabled by default) or by kitchen staff using
        # the "Confirm Payment" button on the order.
        if rec.payment_status != 'success':
            if not self._icp_bool('sskk.self_confirm_payment', default=True):
                return {'ok': False, 'error': 'Your payment is being verified by the kitchen. '
                                              'Your order will start once it is confirmed - please try again shortly.'}
            rec.action_confirm_payment()
        return {'ok': True, 'order_id': rec.name, 'status': rec.order_status}

    @http.route('/sskk/order/status', type='json', auth='public', website=True)
    def order_status(self, order=None, token=None, **kw):
        rec = self._get_order(order, token)
        if not rec:
            return {'ok': False, 'error': 'Order not found.'}
        self._demo_advance(rec)
        return {'ok': True, 'status': rec.order_status, 'feedback_done': bool(rec.rating)}

    @http.route('/sskk/order/feedback', type='json', auth='public', website=True)
    def order_feedback(self, order=None, token=None, rating=5, comments='', **kw):
        rec = self._get_order(order, token)
        if not rec:
            return {'ok': False, 'error': 'Order not found.'}
        if rec.order_status != 'delivered':
            return {'ok': False, 'error': 'Feedback opens once the order is delivered.'}
        try:
            rating = int(rating)
        except (TypeError, ValueError):
            rating = 0
        if rating < 1 or rating > 5:
            return {'ok': False, 'error': 'Please choose a rating from 1 to 5.'}
        rec.write({
            'rating': str(rating),
            'comments': (comments or '').strip()[:1000],
            'feedback_date': fields.Datetime.now(),
        })
        return {'ok': True}
