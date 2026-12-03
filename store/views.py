from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.shortcuts import render,get_object_or_404,redirect
from django.http import JsonResponse,HttpResponse,HttpResponseForbidden
from django.utils import timezone
from django.db.models import Sum,Count
from django.views.decorators.http import require_POST
from .models import Product,Order,Design,Proof,ActivityLog
from .forms import OrderForm,DesignForm,AdminProductForm,AdminTemplateForm,AdminUserForm
from .pricing import calculate_price
from .services import make_proof,render_print_files,merge_csv,log,notify_user,create_invoice


def _save_canvas_payload(instance, request):
    """Validate and persist Fabric canvas JSON plus a high-resolution PNG preview."""
    import base64, json
    from django.core.files.base import ContentFile
    raw = request.POST.get('canvas_json', '{}')
    if len(raw) > 5_000_000:
        raise ValueError('Design data is too large. Reduce image size or number of objects.')
    try:
        payload = json.loads(raw)
    except (TypeError, ValueError):
        raise ValueError('The design canvas data is invalid. Please reload the editor and save again.')
    if not isinstance(payload, dict) or not isinstance(payload.get('objects', []), list):
        raise ValueError('Invalid design canvas structure.')
    if len(payload.get('objects', [])) > 250:
        raise ValueError('A design can contain up to 250 canvas objects.')
    # Server-side print boundary check: do not trust client-only Fabric controls.
    canvas_w = 800.0
    ratio_w = float(instance.width_cm or 5)
    ratio_h = float(instance.height_cm or 5)
    canvas_h = max(240.0, min(1200.0, round(canvas_w * ratio_h / max(.01, ratio_w))))
    safe = 12.0  # keep compatibility with older saved designs; the editor UI uses a wider 38 px margin
    import math
    for obj in payload.get('objects', []):
        if not isinstance(obj, dict):
            raise ValueError('The design contains an invalid canvas object.')
        try:
            left = float(obj.get('left', 0)); top = float(obj.get('top', 0))
            ow = max(1.0, float(obj.get('width', 1)) * abs(float(obj.get('scaleX', 1))))
            oh = max(1.0, float(obj.get('height', 1)) * abs(float(obj.get('scaleY', 1))))
            angle = math.radians(float(obj.get('angle', 0)) % 360)
        except (TypeError, ValueError):
            raise ValueError('The design contains invalid object dimensions.')
        if obj.get('originX') == 'center': left -= ow / 2
        elif obj.get('originX') == 'right': left -= ow
        if obj.get('originY') == 'center': top -= oh / 2
        elif obj.get('originY') == 'bottom': top -= oh
        bw = abs(ow * math.cos(angle)) + abs(oh * math.sin(angle))
        bh = abs(ow * math.sin(angle)) + abs(oh * math.cos(angle))
        if left < safe or top < safe or left + bw > canvas_w - safe or top + bh > canvas_h - safe:
            raise ValueError('One or more objects are outside the printable area. Move them inside the yellow safe-area guide and save again.')
    instance.canvas_json = payload
    preview_data = request.POST.get('canvas_preview', '')
    prefix = 'data:image/png;base64,'
    if not preview_data.startswith(prefix):
        raise ValueError('The design preview could not be prepared. Export/save again from the editor.')
    try:
        binary = base64.b64decode(preview_data.split(',', 1)[1], validate=True)
    except Exception:
        raise ValueError('The design preview data is invalid.')
    if len(binary) > 18 * 1024 * 1024:
        raise ValueError('The exported preview is larger than 18 MB.')
    instance.preview.save('design-preview.png', ContentFile(binary), save=False)
    return instance

def home(request):
    products=Product.objects.filter(active=True); return render(request,'store/home.html',{'products':products})
def product_detail(request,slug):
    product=get_object_or_404(Product,slug=slug,active=True); price=calculate_price(product.base_price,100,5,5,product.material_options()[0] if product.material_options() else 'Standard')
    return render(request,'store/product.html',{'product':product,'price':price})
def signup(request):
    form=UserCreationForm(request.POST or None)
    if request.method=='POST' and form.is_valid(): user=form.save(); login(request,user); return redirect('dashboard')
    return render(request,'registration/signup.html',{'form':form})
@login_required
def create_order(request,slug):
    product=get_object_or_404(Product,slug=slug,active=True); form=OrderForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        obj=form.save(commit=False); obj.customer=request.user; obj.product=product
        selected_design=request.POST.get('design_id')
        if not selected_design:
            form.add_error(None,'Create or upload a design in the Design Studio first, then select it here.')
        else:
            obj.design=get_object_or_404(Design,pk=selected_design,customer=request.user,product=product)
            design_ratio=float(obj.design.width_cm)/max(.01,float(obj.design.height_cm))
            order_ratio=float(obj.width_cm)/max(.01,float(obj.height_cm))
            if abs(design_ratio-order_ratio)/max(.01,design_ratio) > .01:
                form.add_error(None,'Order dimensions must keep the saved design aspect ratio. Edit the design dimensions first if you need a different shape.')
        if not form.errors and (obj.width_cm<product.min_width_cm or obj.width_cm>product.max_width_cm or obj.height_cm<product.min_height_cm or obj.height_cm>product.max_height_cm):
            form.add_error(None,'Selected dimensions are outside this product print range.')
        elif not form.errors:
            price=calculate_price(product.base_price,obj.quantity,obj.width_cm,obj.height_cm,obj.material)
            for key in ['unit_price','discount_percent','subtotal','tax_amount','total']: setattr(obj,key,price[key])
            obj.configuration={'material':obj.material,'orientation':obj.orientation,'width_cm':str(obj.width_cm),'height_cm':str(obj.height_cm)}; obj.status='order'; obj.save(); log(obj,request.user,'Order placed','Order captured; payment is pending.')
            messages.success(request,f'Order #{obj.pk} created. Continue to demo checkout.'); notify_user(obj,'Digital Heroes order received',f'Your order #{obj.pk} has been created.'); return redirect('checkout',order_id=obj.pk)
    return render(request,'store/order.html',{'form':form,'product':product,'designs':Design.objects.filter(customer=request.user,product=product)})
@login_required
def checkout(request,order_id):
    order=get_object_or_404(Order,pk=order_id,customer=request.user)
    if request.method=='POST':
        # Demonstration checkout only; replace with Stripe/Razorpay hosted checkout before real payments.
        order.payment_status='demo_paid'; order.status='artwork'; order.save(); log(order,request.user,'Demo payment completed','No real money was charged.')
        create_invoice(order); notify_user(order,'Digital Heroes payment update',f'Demo payment recorded for order #{order.pk}. No real money was charged.'); messages.success(request,'Demo payment recorded — no real money charged.'); return redirect('dashboard')
    return render(request,'store/checkout.html',{'order':order})
@login_required
def dashboard(request):
    orders=Order.objects.filter(customer=request.user).select_related('product','design').prefetch_related('proofs'); designs=Design.objects.filter(customer=request.user)
    return render(request,'store/dashboard.html',{'orders':orders,'designs':designs})
@login_required
def design_studio(request,slug):
    product=get_object_or_404(Product,slug=slug,active=True); form=DesignForm(request.POST or None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        design=form.save(commit=False); design.customer=request.user; design.product=product
        try:
            design = _save_canvas_payload(design, request)
            if design.width_cm < product.min_width_cm or design.width_cm > product.max_width_cm or design.height_cm < product.min_height_cm or design.height_cm > product.max_height_cm:
                form.add_error(None, 'Design dimensions are outside this product range.')
            else:
                design.save(); messages.success(request,'Design saved to your account.'); return redirect('dashboard')
        except ValueError as exc:
            form.add_error(None, str(exc))
    return render(request,'store/designer.html',{'product':product,'form':form,'templates':list(product.templates.filter(active=True).values('id','name','canvas_json'))})
@login_required
def edit_design(request,design_id):
    design=get_object_or_404(Design,pk=design_id)
    if not request.user.is_staff and design.customer_id != request.user.id:
        return HttpResponseForbidden('You cannot edit another customer’s artwork.')
    form=DesignForm(request.POST or None,request.FILES or None,instance=design)
    if request.method=='POST' and form.is_valid():
        obj=form.save(commit=False)
        try:
            obj = _save_canvas_payload(obj, request)
            if obj.width_cm < obj.product.min_width_cm or obj.width_cm > obj.product.max_width_cm or obj.height_cm < obj.product.min_height_cm or obj.height_cm > obj.product.max_height_cm:
                form.add_error(None, 'Design dimensions are outside this product range.')
            else:
                obj.save(); messages.success(request,'Design updated.'); return redirect('production' if request.user.is_staff else 'dashboard')
        except ValueError as exc:
            form.add_error(None, str(exc))
    return render(request,'store/designer.html',{'product':design.product,'form':form,'design':design,'templates':list(design.product.templates.filter(active=True).values('id','name','canvas_json'))})
@login_required
def price_api(request,slug):
    product=get_object_or_404(Product,slug=slug,active=True)
    try: result=calculate_price(product.base_price,request.GET.get('quantity',100),request.GET.get('width',5),request.GET.get('height',5),request.GET.get('material','Standard'))
    except Exception: return JsonResponse({'error':'Invalid configuration'},status=400)
    return JsonResponse({k:str(v) for k,v in result.items()})
def is_staff(user): return user.is_authenticated and user.is_staff
@user_passes_test(is_staff)
def production(request):
    orders=Order.objects.select_related('customer','product').all(); status=request.GET.get('status'); q=request.GET.get('q')
    if status: orders=orders.filter(status=status)
    if q: orders=orders.filter(customer__username__icontains=q) | orders.filter(product__name__icontains=q) | orders.filter(pk__icontains=q if q.isdigit() else '-1')
    stats={'orders':Order.objects.count(),'revenue':Order.objects.filter(payment_status__in=['paid','demo_paid']).aggregate(v=Sum('total'))['v'] or 0,'active':Order.objects.exclude(status__in=['completed','cancelled']).count(),'completed':Order.objects.filter(status='completed').count()}
    return render(request,'store/production.html',{'orders':orders,'stats':stats,'statuses':Order.STATUS})
@user_passes_test(is_staff)
@require_POST
def update_status(request,order_id):
    order=get_object_or_404(Order,pk=order_id); new=request.POST.get('status')
    if new not in dict(Order.STATUS): return HttpResponseForbidden()
    latest_proof=order.proofs.order_by('-version').first()
    if new in ['production','completed']:
        if not latest_proof or not latest_proof.approved:
            messages.error(request,'The latest proof must be approved by the customer before production.'); return redirect('production')
        if not order.production_pdf or not order.production_png or order.production_proof_version != latest_proof.version:
            messages.error(request,'Generate PDF and PNG from the latest approved proof before moving this job into production.'); return redirect('production')
    order.status=new; order.save(); log(order,request.user,'Status changed',dict(Order.STATUS)[new]); messages.success(request,f'Order #{order.pk} updated.'); notify_user(order,'Order status updated',f'Order #{order.pk} is now {dict(Order.STATUS)[new]}.'); return redirect('production')
@login_required
def approve_proof(request,proof_id):
    proof=get_object_or_404(Proof,pk=proof_id,order__customer=request.user)
    if proof.version != (proof.order.proofs.order_by('-version').values_list('version',flat=True).first() or 0): return HttpResponseForbidden('Only the latest proof can be approved.')
    if request.method=='POST': proof.approved=True; proof.approved_by=request.user; proof.approved_at=timezone.now(); proof.change_request=''; proof.save(); proof.order.status='proof'; proof.order.save(); log(proof.order,request.user,'Proof approved',f'Approved proof v{proof.version}'); messages.success(request,'Proof approval recorded.'); notify_user(proof.order,'Proof approved',f'Proof v{proof.version} approved for order #{proof.order_id}.')
    return redirect('dashboard')
@login_required
def request_revision(request,proof_id):
    proof=get_object_or_404(Proof,pk=proof_id,order__customer=request.user)
    latest_version=proof.order.proofs.order_by('-version').values_list('version',flat=True).first() or 0
    if proof.version != latest_version or proof.approved:
        return HttpResponseForbidden('Only the latest unapproved proof can receive a revision request.')
    if request.method=='POST':
        text=request.POST.get('change_request','').strip()
        if text: proof.change_request=text; proof.save(); proof.order.status='proof'; proof.order.save(update_fields=['status','updated_at']); log(proof.order,request.user,'Revision requested',text); messages.success(request,'Revision request sent to the production team.'); notify_user(proof.order,'Proof revision requested',f'A revision was requested for order #{proof.order_id}: {text}')
    return redirect('dashboard')
@login_required
def reorder(request,order_id):
    old=get_object_or_404(Order,pk=order_id,customer=request.user)
    design_copy=old.design
    approved=old.proofs.filter(approved=True).order_by('-version').first()
    if old.design and approved:
        # Reorder from the immutable approved proof snapshot, not a later-edited design.
        design_copy=Design.objects.create(customer=request.user,product=old.product,name=f'{old.design.name} — reorder',canvas_json=approved.canvas_json or old.design.canvas_json,width_cm=old.design.width_cm,height_cm=old.design.height_cm)
        if approved.preview:
            from django.core.files.base import ContentFile
            approved.preview.open('rb')
            try: design_copy.preview.save(f'reorder-order-{old.pk}-proof-v{approved.version}.png',ContentFile(approved.preview.read()),save=True)
            finally: approved.preview.close()
    price=calculate_price(old.product.base_price,old.quantity,old.width_cm,old.height_cm,old.material)
    new=Order.objects.create(customer=request.user,product=old.product,design=design_copy,quantity=old.quantity,width_cm=old.width_cm,height_cm=old.height_cm,material=old.material,orientation=old.orientation,configuration=old.configuration,**price,status='order')
    log(new,request.user,'Reorder created',f'Copied configuration and approved artwork snapshot from order #{old.pk}'); return redirect('checkout',order_id=new.pk)
@user_passes_test(is_staff)
def create_proof(request,order_id):
    order=get_object_or_404(Order,pk=order_id)
    if request.method=='POST': make_proof(order,request.user); messages.success(request,'New proof version created.'); return redirect('production')
    return HttpResponseForbidden()
@user_passes_test(is_staff)
@require_POST
def generate_files(request,order_id):
    order=get_object_or_404(Order,pk=order_id)
    latest_proof=order.proofs.order_by('-version').first()
    if not latest_proof or not latest_proof.approved: messages.error(request,'Approve the latest proof before generating production files.')
    else:
        try:
            render_print_files(order); messages.success(request,'Production PDF and PNG generated from the exact approved proof.')
        except Exception as exc:
            messages.error(request, f'Production export failed: {exc}')
    return redirect('production')
@user_passes_test(is_staff)
def csv_merge(request,order_id):
    order=get_object_or_404(Order,pk=order_id)
    if request.method=='POST' and request.FILES.get('csv_file'):
        try: count=merge_csv(order,request.FILES['csv_file']); messages.success(request,f'{count} CSV rows processed.')
        except Exception as e: messages.error(request,str(e))
    return redirect('production')
@user_passes_test(is_staff)
def download_output(request,order_id,kind):
    # Production outputs are staff-only per the PRD; customers only see proofs and receipts.
    order=get_object_or_404(Order,pk=order_id)
    if kind in ['pdf','png']:
        latest = order.proofs.order_by('-version').first()
        if not latest or not latest.approved or order.production_proof_version != latest.version:
            return HttpResponseForbidden('Production files are not current for the latest approved proof.')
    if kind=='pdf': field=order.production_pdf
    elif kind=='png': field=order.production_png
    elif kind=='csv': field=order.csv_output
    elif kind=='zip': field=order.csv_zip
    else: return HttpResponseForbidden()
    if not field: messages.error(request,'File is not available yet.'); return redirect('dashboard' if not request.user.is_staff else 'production')
    from django.http import FileResponse
    return FileResponse(field.open('rb'),as_attachment=True)

@login_required
def download_invoice(request,order_id):
    from django.http import FileResponse
    order=get_object_or_404(Order,pk=order_id,customer=request.user)
    if not order.invoice_pdf: create_invoice(order)
    return FileResponse(order.invoice_pdf.open('rb'),as_attachment=True,filename=f'invoice-{order.pk}.pdf')

@user_passes_test(is_staff)
def accounting_export(request):
    import csv
    from django.http import HttpResponse
    response=HttpResponse(content_type='text/csv'); response['Content-Disposition']='attachment; filename="digital-heroes-accounting-export.csv"'
    writer=csv.writer(response); writer.writerow(['order_id','created_at','customer','product','quantity','subtotal','tax','total','payment_status','order_status'])
    for o in Order.objects.select_related('customer','product').all(): writer.writerow([o.pk,o.created_at.isoformat(),o.customer.email,o.product.name,o.quantity,o.subtotal,o.tax_amount,o.total,o.payment_status,o.status])
    return response


# ---------------------------------------------------------------------------
# First-party Digital Heroes admin workspace. No Django admin UI is required.
# ---------------------------------------------------------------------------
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.urls import reverse
from .models import DesignTemplate, DIVISIONS

@user_passes_test(is_staff)
def admin_home(request):
    orders=Order.objects.select_related('customer','product').prefetch_related('proofs')
    recent=orders[:8]
    paid=orders.filter(payment_status__in=['paid','demo_paid']).aggregate(v=Sum('total'))['v'] or 0
    division_stats=[]
    for key,label in DIVISIONS:
        division_stats.append({'label':label,'count':orders.filter(product__division=key).count()})
    context={'stats':{'orders':orders.count(),'customers':get_user_model().objects.filter(is_staff=False).count(),'products':Product.objects.count(),'active':orders.exclude(status__in=['completed','cancelled']).count(),'completed':orders.filter(status='completed').count(),'revenue':paid},'recent':recent,'division_stats':division_stats,'pending_proofs':Proof.objects.filter(approved=False).count(),'products_count':Product.objects.count(),'customers_count':get_user_model().objects.filter(is_staff=False).count()}
    return render(request,'store/admin_home.html',context)

@user_passes_test(is_staff)
def admin_products(request):
    q=request.GET.get('q','').strip(); products=Product.objects.all()
    if q: products=products.filter(Q(name__icontains=q)|Q(slug__icontains=q)|Q(division__icontains=q))
    return render(request,'store/admin_products.html',{'products':products,'q':q})

@user_passes_test(is_staff)
def admin_product_create(request):
    form=AdminProductForm(request.POST or None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        obj=form.save(); messages.success(request,f'{obj.name} created.'); return redirect('admin_products')
    return render(request,'store/admin_product_form.html',{'form':form,'heading':'Create product'})

@user_passes_test(is_staff)
def admin_product_edit(request,product_id):
    obj=get_object_or_404(Product,pk=product_id); form=AdminProductForm(request.POST or None,request.FILES or None,instance=obj)
    if request.method=='POST' and form.is_valid():
        form.save(); messages.success(request,'Product updated.'); return redirect('admin_products')
    return render(request,'store/admin_product_form.html',{'form':form,'heading':f'Edit {obj.name}','product':obj})

@user_passes_test(is_staff)
@require_POST
def admin_product_delete(request,product_id):
    obj=get_object_or_404(Product,pk=product_id)
    if obj.order_set.exists():
        obj.active=False; obj.save(); messages.warning(request,'Product is used by orders, so it was archived instead of deleted.')
    else:
        obj.delete(); messages.success(request,'Product deleted.')
    return redirect('admin_products')

@user_passes_test(is_staff)
def admin_customers(request):
    User=get_user_model(); q=request.GET.get('q','').strip(); users=User.objects.annotate(order_count=Count('print_orders')).order_by('-date_joined')
    if q: users=users.filter(Q(username__icontains=q)|Q(email__icontains=q)|Q(first_name__icontains=q)|Q(last_name__icontains=q))
    return render(request,'store/admin_customers.html',{'customers':users,'q':q})

@user_passes_test(is_staff)
def admin_customer_edit(request,user_id):
    User=get_user_model(); obj=get_object_or_404(User,pk=user_id); form=AdminUserForm(request.POST or None,instance=obj)
    if request.method=='POST' and form.is_valid():
        if obj.pk==request.user.pk and not form.cleaned_data['is_staff']:
            form.add_error('is_staff','You cannot remove your own administrator access here.')
        else:
            form.save(); messages.success(request,'User account updated.'); return redirect('admin_customers')
    return render(request,'store/admin_user_form.html',{'form':form,'customer':obj})

@user_passes_test(is_staff)
def admin_templates(request):
    templates=DesignTemplate.objects.select_related('product').all()
    return render(request,'store/admin_templates.html',{'templates':templates})

@user_passes_test(is_staff)
def admin_template_create(request):
    form=AdminTemplateForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        form.save(); messages.success(request,'Design template created.'); return redirect('admin_templates')
    return render(request,'store/admin_template_form.html',{'form':form,'heading':'Create design template'})

@user_passes_test(is_staff)
def admin_template_edit(request,template_id):
    obj=get_object_or_404(DesignTemplate,pk=template_id); form=AdminTemplateForm(request.POST or None,instance=obj)
    if request.method=='POST' and form.is_valid():
        form.save(); messages.success(request,'Design template updated.'); return redirect('admin_templates')
    return render(request,'store/admin_template_form.html',{'form':form,'heading':'Edit design template'})

@user_passes_test(is_staff)
def admin_reports(request):
    orders=Order.objects.select_related('product')
    family=[{'label':label,'count':orders.filter(product__division=key).count(),'revenue':orders.filter(product__division=key,payment_status__in=['paid','demo_paid']).aggregate(v=Sum('total'))['v'] or 0} for key,label in DIVISIONS]
    return render(request,'store/admin_reports.html',{'family':family,'stats':{'orders':orders.count(),'revenue':orders.filter(payment_status__in=['paid','demo_paid']).aggregate(v=Sum('total'))['v'] or 0,'completed':orders.filter(status='completed').count(),'customers':get_user_model().objects.filter(is_staff=False).count()}})
