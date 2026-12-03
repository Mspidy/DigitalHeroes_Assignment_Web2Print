# Digital Heroes — Dark + Yellow Web-to-Print Studio

Django web-to-print application based on the supplied Digital Heroes PRD Level 2. The application includes a customer storefront/workspace, a first-party in-app admin workspace (not Django Admin), production queue, proof versioning and a browser-based 2D design editor with a live 3D product mockup.

## Included modules

### Customer side
- Registration, login and profile session.
- Six product divisions: labels & stickers, race & event numbers, MTB boards, stamps, trophies and laser-cut work.
- Parameter-driven product configuration and sample live pricing calculator.
- **2D Design Studio:** text/headings, font family/size/weight/italic/underline/alignment, fill and stroke colour, opacity, shapes, line, star, QR placeholder, PNG/JPEG/WebP/SVG image upload, move/resize/rotate, flip, duplicate, delete, arrange front/back, center alignment, layers list, undo/redo, zoom, grid, background colour, physical width/height ratio, print-safe bounds, PNG and SVG preview export, saved design JSON and high-resolution preview.
- **3D product mockup:** Three.js scene maps the current 2D artwork to a product-shaped substrate; includes product-family geometry variations, rotate by drag, auto rotation and zoom. It is a visual product mockup, not a CAD/parametric model editor or STL manufacturing export.
- Artwork file attachment path, order capture, demo checkout, invoice, order history, latest-proof approval/change request, saved designs and reorder.

### Admin side (inside Digital Heroes)
- Custom `/admin-panel/` workspace; Django `/admin/` is not routed.
- Overview analytics, product create/edit/archive, pricing inputs, customer/staff account access, design template CRUD and reports.
- `/production/` job queue with search/status filtering, artwork editor access, proof creation, latest-proof status, PDF/PNG generation, CSV merge, file download and accounting CSV export.
- Production file generation is blocked until the **latest** proof has been approved by the customer. The renderer reads the saved preview from that exact approved proof version, not a later-edited customer design.

## Setup (Windows PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate --fake-initial
python manage.py seed_products
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000`.
- Storefront: `/`
- Signup/login: `/accounts/signup/`, `/accounts/login/`
- Customer workspace: `/dashboard/`
- Design Studio: open a product and choose **Open design studio**
- Staff production queue: `/production/`
- Custom admin workspace: `/admin-panel/`
- Products: `/admin-panel/products/`
- Customers/staff: `/admin-panel/customers/`
- Design templates: `/admin-panel/templates/`
- Reports: `/admin-panel/reports/`

For an existing local database from the previous starter build, back up `db.sqlite3` and `media/` first; `migrate --fake-initial` adopts the existing base tables and applies the added proof-version field. For a fresh database, the same command performs normal migrations. Create an admin/staff login with `createsuperuser`; Django superusers have staff access. Day-to-day administration happens inside the Digital Heroes UI.

## Main workflow test
1. Create a customer account and open a product.
2. Open Design Studio; create artwork, set physical dimensions, save it.
3. Return to product configuration, select the saved design, create an order and continue through the **demo** checkout.
4. Sign in as staff; open `/production/`; open **Edit artwork** if a revision is required, then create a new proof.
5. Sign in as the customer; only the latest proof can be approved or sent back for changes.
6. Sign in as staff; generate production PDF/PNG only after the latest proof is approved. Move the order through production/completed.
7. Customer can view order history, latest proof state, invoice and reorder. Production output remains staff-only.

## Important boundaries before commercial printing
- The PRD does not supply approved price tables, tax rules, payment credentials, colour profiles, fonts, material-specific bleed, cutter marks, or press-specific preflight profiles. Sample pricing is illustrative and must be replaced by signed-off business rules.
- Checkout records `demo_paid` only; it does not charge money. Integrate a hosted provider such as Razorpay/Stripe and verify signed webhooks before live payments.
- The 2D editor uses Fabric.js 5 from a CDN and the 3D mockup uses Three.js from a CDN; a browser internet connection is needed for those libraries. If CDN scripts are blocked, the studio cannot initialize.
- The 3D module is a visual preview of a 2D print design on simplified product-family geometry. It does not create editable 3D CAD geometry, texture maps for manufacturing, or STL/OBJ exports.
- Production PNG/PDF generation uses the exact approved proof preview, resizes it to configured product dimensions/DPI, adds edge-extended bleed and trim marks in the PDF. This is a functional raster print-output foundation, not a press-certified prepress engine. It does not yet embed licensed fonts, convert to CMYK/ICC, preserve vector paths, inspect spot colours, or run a full PDF/SVG/AI preflight. Confirm source artwork effective resolution before sending to a commercial press.
- CSV merge currently generates a basic per-row artwork ZIP and manifest; full template-aware variable placeholder binding, shrink-to-fit, tracking and min/max font rules still need product-specific QA.
- PDF/AI file attachment is stored as an original attachment; the in-browser canvas editor directly imports raster images and SVG. It does not parse native Illustrator AI/PDF pages into editable Fabric layers.
- Email uses Django's configured email backend (console by default locally). Configure SMTP for delivery. Xero is not connected without API credentials.
- Replace development secrets, set `DEBUG=False`, exact `ALLOWED_HOSTS`, HTTPS, PostgreSQL, private media/object storage, backups, monitoring, malware scanning, rate limits and payment webhooks before public deployment.

## Design system
- Default appearance: premium charcoal/black with yellow (`#F5C400`) primary accent.
- Responsive customer and staff views; custom admin and production workflows are part of the application rather than Django Admin.
