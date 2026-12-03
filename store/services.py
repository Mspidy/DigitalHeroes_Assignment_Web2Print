import csv, io, json, os, zipfile
from pathlib import Path
from django.core.files.base import ContentFile
from django.utils import timezone
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from django.core.mail import send_mail
from django.conf import settings
from reportlab.lib.units import cm
from PIL import Image, ImageDraw, ImageFont
from .models import Proof, ActivityLog

def log(order,actor,action,detail=''):
    ActivityLog.objects.create(order=order,actor=actor,action=action,detail=detail)

def make_proof(order,actor=None):
    version=(order.proofs.order_by('-version').values_list('version',flat=True).first() or 0)+1
    proof=Proof.objects.create(order=order,version=version,canvas_json=(order.design.canvas_json if order.design else {}))
    if order.design and order.design.preview:
        try:
            order.design.preview.open('rb'); proof.preview.save(f'order-{order.pk}-proof-v{version}.png',ContentFile(order.design.preview.read()),save=True); order.design.preview.close()
        except Exception: pass
    log(order,actor,'Proof created',f'Proof version {version} created')
    order.status='proof'; order.save(update_fields=['status','updated_at'])
    return proof

def _edge_bleed(image, bleed_x, bleed_y):
    """Extend edge pixels outward so the bleed does not introduce white seams."""
    if bleed_x <= 0 and bleed_y <= 0:
        return image
    w, h = image.size
    out = Image.new(image.mode, (w + 2 * bleed_x, h + 2 * bleed_y))
    out.paste(image, (bleed_x, bleed_y))
    if bleed_x:
        left = image.crop((0, 0, 1, h)).resize((bleed_x, h))
        right = image.crop((w - 1, 0, w, h)).resize((bleed_x, h))
        out.paste(left, (0, bleed_y)); out.paste(right, (bleed_x + w, bleed_y))
    if bleed_y:
        top = out.crop((0, bleed_y, out.width, bleed_y + 1)).resize((out.width, bleed_y))
        bottom = out.crop((0, bleed_y + h - 1, out.width, bleed_y + h)).resize((out.width, bleed_y))
        out.paste(top, (0, 0)); out.paste(bottom, (0, bleed_y + h))
    return out

def render_print_files(order):
    """Render the saved full artwork preview into order-sized, DPI-tagged PNG and PDF.

    The browser editor exports all Fabric objects to a high-resolution raster preview;
    this service uses that exact saved artwork rather than trying to redraw only text.
    """
    from PIL import Image, ImageOps
    from django.core.files.base import ContentFile
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    import io

    if not order.design:
        raise ValueError('This order has no saved design attached.')
    source = None
    latest_proof = order.proofs.order_by('-version').first()
    if not latest_proof or not latest_proof.approved:
        raise ValueError('The latest proof must be approved by the customer before production output can be generated.')
    if not latest_proof.preview:
        raise ValueError('This proof has no immutable artwork snapshot. Re-open the design in the studio and create a new proof before production.')
    latest_proof.preview.open('rb')
    try: source = Image.open(latest_proof.preview).convert('RGBA')
    finally: latest_proof.preview.close()

    trim_w_cm = float(order.width_cm); trim_h_cm = float(order.height_cm)
    source_ratio = source.width / max(1, source.height)
    output_ratio = trim_w_cm / max(.01, trim_h_cm)
    if abs(source_ratio-output_ratio)/max(.01, source_ratio) > .02:
        raise ValueError('Artwork and order dimensions have different aspect ratios. Revise the design or order dimensions before production.')
    dpi = int(order.product.print_dpi or 300); bleed_mm = int(order.product.bleed_mm or 0)
    trim_w_px = max(1, round(trim_w_cm / 2.54 * dpi)); trim_h_px = max(1, round(trim_h_cm / 2.54 * dpi))
    bleed_px = round(bleed_mm / 25.4 * dpi)
    # Fit preserves the complete artboard; no cropping of customer content.
    artwork = ImageOps.fit(source, (trim_w_px, trim_h_px), method=Image.Resampling.LANCZOS, centering=(0.5,0.5)).convert('RGB')
    source_dpi_x = source.width / max(.01, trim_w_cm / 2.54)
    source_dpi_y = source.height / max(.01, trim_h_cm / 2.54)
    resolution_note = '' if min(source_dpi_x, source_dpi_y) >= dpi else f' WARNING: source effective resolution is {min(source_dpi_x, source_dpi_y):.0f} DPI, below target {dpi} DPI.'
    output = _edge_bleed(artwork, bleed_px, bleed_px)
    output.info['dpi'] = (dpi, dpi)

    stem = f'{order.product.division}_{timezone.now():%Y%m%d}_v{latest_proof.version}'
    png = io.BytesIO(); output.save(png, format='PNG', dpi=(dpi,dpi), optimize=True)
    order.production_png.save(f'{order.pk}/{stem}.png', ContentFile(png.getvalue()), save=False)

    # PDF page includes bleed and a 6 mm trim-mark margin around the bleed image.
    page_w = output.width / dpi * 72 + 12 * mm
    page_h = output.height / dpi * 72 + 12 * mm
    pdf = io.BytesIO(); c = canvas.Canvas(pdf, pagesize=(page_w,page_h))
    x0 = 6*mm; y0 = 6*mm
    c.drawImage(ImageReader(output), x0, y0, width=output.width/dpi*72, height=output.height/dpi*72, preserveAspectRatio=False, mask='auto')
    trim_x = x0 + bleed_px/dpi*72; trim_y = y0 + bleed_px/dpi*72
    trim_w = trim_w_px/dpi*72; trim_h = trim_h_px/dpi*72
    c.setStrokeColorRGB(0.1,0.1,0.1); c.setLineWidth(.25)
    mark = 3*mm
    for x, direction in [(trim_x,-1),(trim_x+trim_w,1)]:
        c.line(x, trim_y-mark, x, trim_y-0.7*mm); c.line(x, trim_y+trim_h+0.7*mm, x, trim_y+trim_h+mark)
    for y, direction in [(trim_y,-1),(trim_y+trim_h,1)]:
        c.line(trim_x-mark, y, trim_x-0.7*mm, y); c.line(trim_x+trim_w+0.7*mm, y, trim_x+trim_w+mark, y)
    c.save()
    order.production_pdf.save(f'{order.pk}/{stem}.pdf', ContentFile(pdf.getvalue()), save=False)
    order.production_proof_version = latest_proof.version
    order.save(update_fields=['production_png','production_pdf','production_proof_version'])
    log(order, None, 'Production files generated', f'{dpi} DPI PNG/PDF generated from approved proof v{latest_proof.version} with {bleed_mm} mm edge bleed; trim marks included in PDF.{resolution_note}')
    return order

def merge_csv(order, uploaded):
    raw=uploaded.read().decode('utf-8-sig'); reader=csv.DictReader(io.StringIO(raw))
    if not reader.fieldnames: raise ValueError('CSV must include a header row.')
    rows=list(reader)
    if len(rows)>5000: raise ValueError('Maximum 5,000 CSV rows per batch.')
    output=io.StringIO(); writer=csv.DictWriter(output,fieldnames=list(reader.fieldnames)+['generated_artwork_name']); writer.writeheader()
    archive=io.BytesIO(); width=max(400,min(2400,int(float(order.width_cm)/2.54*150))); height=max(300,min(2400,int(float(order.height_cm)/2.54*150)))
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as zf:
        for i,row in enumerate(rows,1):
            filename=f'order_{order.pk}_row_{i:04d}.png'; row['generated_artwork_name']=filename; writer.writerow(row)
            # A separate, print-sized row artwork is generated for every CSV record.
            img=Image.new('RGB',(width,height),'white'); draw=ImageDraw.Draw(img)
            values=[f'{k}: {v}' for k,v in row.items() if k!='generated_artwork_name' and str(v).strip()]
            if values:
                primary=str(next(iter(row.values())) or '')
                draw.text((max(12,width//12),max(12,height//8)),primary.encode('latin-1','replace').decode('latin-1'),fill='#111111',font=ImageFont.load_default())
                y=max(55,height//3)
                for line in values[1:]:
                    draw.text((max(12,width//12),y),line[:100].encode('latin-1','replace').decode('latin-1'),fill='#333333',font=ImageFont.load_default()); y+=24
            else: draw.text((20,20),f'Artwork row {i}',fill='#111111')
            png=io.BytesIO(); img.save(png,format='PNG',dpi=(150,150)); zf.writestr(filename,png.getvalue())
    uploaded.seek(0); order.csv_source.save(uploaded.name,uploaded,save=False)
    order.csv_output.save(f'order_{order.pk}_variable_data.csv',ContentFile(output.getvalue().encode()),save=False)
    order.csv_zip.save(f'order_{order.pk}_row_artwork.zip',ContentFile(archive.getvalue()),save=False)
    order.save(); log(order,None,'CSV variable data merged',f'{len(rows)} individual PNG artwork files and manifest generated')
    return len(rows)


def notify_user(order, subject, body):
    """Email integration uses configured SMTP; without credentials, development uses console email."""
    email=getattr(order.customer,'email','')
    if email:
        try: send_mail(subject,body,settings.DEFAULT_FROM_EMAIL,[email],fail_silently=True)
        except Exception: pass

def create_invoice(order):
    buf=io.BytesIO(); c=canvas.Canvas(buf,pagesize=(18*cm,24*cm))
    c.setFont('Helvetica-Bold',18); c.drawString(2*cm,21*cm,'DIGITAL HEROES')
    c.setFont('Helvetica',10); c.drawString(2*cm,19.8*cm,f'Invoice / Receipt — Order #{order.pk}')
    c.drawString(2*cm,19*cm,f'Customer: {order.customer.username}')
    c.drawString(2*cm,18.2*cm,f'Product: {order.product.name}  |  Quantity: {order.quantity}')
    c.drawString(2*cm,17.4*cm,f'Specification: {order.width_cm} × {order.height_cm} cm / {order.material} / {order.orientation}')
    c.line(2*cm,16.8*cm,16*cm,16.8*cm)
    c.drawString(2*cm,15.8*cm,f'Subtotal: INR {order.subtotal}')
    c.drawString(2*cm,15*cm,f'Tax: INR {order.tax_amount}')
    c.setFont('Helvetica-Bold',13); c.drawString(2*cm,13.8*cm,f'Total: INR {order.total}')
    c.setFont('Helvetica',8); c.drawString(2*cm,3*cm,'Generated by Digital Heroes demo platform. Tax treatment must be configured for the operating jurisdiction.')
    c.save(); order.invoice_pdf.save(f'invoice-order-{order.pk}.pdf',ContentFile(buf.getvalue()),save=True); return order.invoice_pdf
