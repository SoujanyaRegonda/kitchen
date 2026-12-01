# SSK Kitchen – Online Food Ordering for Odoo 18

[![License: LGPL-3](https://img.shields.io/badge/license-LGPL--3-blue.svg)](LICENSE)
![Odoo 18.0](https://img.shields.io/badge/Odoo-18.0-875a7b.svg)

Single-page food ordering website for Odoo with a minimum-quantity menu, GST, **UPI QR payment**,
**live order tracking** and customer feedback. Orders are managed from the Odoo backend.

![Storefront](sskk_kitchen/static/description/screenshot_01_storefront.png)

## Features

**Customer (website, `/sskk-kitchen`)**
- Step-by-step flow: Menu → Cart → Details → Review → Pay → Track
- Two-column menu with search, "selected only" filter, photos or emoji icons
- Minimum order quantity per dish
- Live receipt with GST and delivery charge
- UPI QR code (generated on your server) and "Open in UPI app" link
- Live order status and 1–5 star feedback after delivery
- Light/dark mode, mobile friendly

**Kitchen team (Odoo backend)**
- Menu Items: price, minimum qty, column, photo, emoji, description, show/hide, drag to re-order
- Orders: Confirm Payment → Start Preparing → Out for Delivery → Mark Delivered
- Ratings and comments stored on the order
- Settings page: kitchen name, tagline, address, phone, GST %, delivery charge, UPI ID, payment confirmation mode
- Access groups: *Kitchen Staff* and *Kitchen Manager*

## Installation

1. Clone this repository (use the branch that matches your Odoo version):
   ```bash
   git clone -b 18.0 https://github.com/<your-user>/<your-repo>.git
   ```
2. Add the repository folder to your Odoo `addons_path`, restart Odoo and update the apps list.
3. Install **Online Food Ordering with UPI QR Payment & Live Tracking** (technical name `sskk_kitchen`).

Requires only the standard `website` module. No extra Python packages are needed.

## Configuration

1. **SSK Kitchen → Settings**: fill in kitchen details, GST %, delivery charge and your **UPI ID**.
   Online ordering stays disabled until a UPI ID is set.
2. **SSK Kitchen → Menu Items**: add your dishes.
3. Give users the group **Kitchen Staff** (process orders) or **Kitchen Manager** (also edit menu and settings)
   in *Settings → Users*.

## Payment confirmation

The app creates a UPI QR/payment link for the exact amount. It does **not** receive bank notifications.
In *Settings* choose whether the **customer** confirms payment (default) or only **staff** can press *Confirm Payment*.

## Demo data

Installing with demo data adds three sample dishes and enables *Demo Mode* (orders advance automatically
so the tracking screen can be previewed). Demo Mode is off for normal installations.

## JSON endpoints

| URL | Description |
|-----|-------------|
| `GET /sskk/api/menu` | Published menu items |
| `GET /sskk/api/order/<order id>?token=<token>` | One order (token required) |

## Credits

Author: Soujanya Regonda

## License

[LGPL-3](LICENSE)
