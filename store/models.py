from django.conf import settings
from django.db import models
from django.utils.text import slugify
from django.utils import timezone

DIVISIONS = [
    ("labels", "Labels & Stickers"), ("race", "Race & Event Numbers"),
    ("mtb", "MTB Boards"), ("stamps", "Stamps"), ("trophies", "Trophies"),
    ("laser", "Laser-cut Work"),
]
class Product(models.Model):
    name=models.CharField(max_length=140); slug=models.SlugField(unique=True,blank=True)
    division=models.CharField(max_length=20,choices=DIVISIONS); description=models.TextField(blank=True)
    base_price=models.DecimalField(max_digits=10,decimal_places=2,default=5)
    unit_label=models.CharField(max_length=30,default='piece'); active=models.BooleanField(default=True)
    image=models.ImageField(upload_to='products/',blank=True,null=True)
    min_width_cm=models.DecimalField(max_digits=7,decimal_places=2,default=1); max_width_cm=models.DecimalField(max_digits=7,decimal_places=2,default=100)
    min_height_cm=models.DecimalField(max_digits=7,decimal_places=2,default=1); max_height_cm=models.DecimalField(max_digits=7,decimal_places=2,default=100)
    materials=models.CharField(max_length=300,default='Standard,Vinyl,Premium')
    bleed_mm=models.PositiveSmallIntegerField(default=3); print_dpi=models.PositiveSmallIntegerField(default=300)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['division','name']
    def save(self,*a,**kw):
        if not self.slug:self.slug=slugify(self.name)
        super().save(*a,**kw)
    def material_options(self): return [x.strip() for x in self.materials.split(',') if x.strip()]
    def __str__(self): return self.name

class DesignTemplate(models.Model):
    product=models.ForeignKey(Product,on_delete=models.CASCADE,related_name='templates'); name=models.CharField(max_length=140); description=models.CharField(max_length=255,blank=True)
    canvas_json=models.JSONField(default=dict,blank=True); active=models.BooleanField(default=True); created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['product__name','name']
    def __str__(self): return f'{self.product.name} / {self.name}'

class Design(models.Model):
    customer=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='designs')
    product=models.ForeignKey(Product,on_delete=models.PROTECT); name=models.CharField(max_length=140,default='Untitled design')
    canvas_json=models.JSONField(default=dict,blank=True); artwork=models.FileField(upload_to='artwork/',blank=True)
    preview=models.ImageField(upload_to='design_previews/',blank=True); width_cm=models.DecimalField(max_digits=7,decimal_places=2,default=5)
    height_cm=models.DecimalField(max_digits=7,decimal_places=2,default=5); created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
    def __str__(self): return self.name

class Order(models.Model):
    STATUS=[('quote','Quote'),('order','Order'),('artwork','Artwork'),('proof','Proof'),('production','Production'),('completed','Completed'),('cancelled','Cancelled')]
    PAYMENT=[('pending','Pending'),('demo_paid','Demo paid'),('paid','Paid'),('failed','Failed'),('refunded','Refunded')]
    customer=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='print_orders')
    product=models.ForeignKey(Product,on_delete=models.PROTECT); design=models.ForeignKey(Design,null=True,blank=True,on_delete=models.SET_NULL)
    quantity=models.PositiveIntegerField(default=100); width_cm=models.DecimalField(max_digits=7,decimal_places=2,default=5); height_cm=models.DecimalField(max_digits=7,decimal_places=2,default=5)
    material=models.CharField(max_length=80,default='Standard'); orientation=models.CharField(max_length=20,default='Portrait')
    configuration=models.JSONField(default=dict,blank=True); unit_price=models.DecimalField(max_digits=10,decimal_places=2); discount_percent=models.DecimalField(max_digits=5,decimal_places=2,default=0)
    subtotal=models.DecimalField(max_digits=12,decimal_places=2,default=0); tax_amount=models.DecimalField(max_digits=12,decimal_places=2,default=0); total=models.DecimalField(max_digits=12,decimal_places=2)
    status=models.CharField(max_length=20,choices=STATUS,default='quote'); payment_status=models.CharField(max_length=20,choices=PAYMENT,default='pending')
    production_pdf=models.FileField(upload_to='production/',blank=True); production_png=models.FileField(upload_to='production/',blank=True); production_proof_version=models.PositiveIntegerField(default=0); invoice_pdf=models.FileField(upload_to='invoices/',blank=True)
    csv_source=models.FileField(upload_to='variable_data/',blank=True); csv_output=models.FileField(upload_to='variable_data/output/',blank=True); csv_zip=models.FileField(upload_to='variable_data/output/',blank=True)
    created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
    class Meta: ordering=['-created_at']
    def __str__(self): return f'Order #{self.pk} — {self.product.name}'

class Proof(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='proofs'); version=models.PositiveIntegerField()
    canvas_json=models.JSONField(default=dict,blank=True)
    file=models.FileField(upload_to='proofs/',blank=True); preview=models.ImageField(upload_to='proof_previews/',blank=True)
    approved=models.BooleanField(default=False); change_request=models.TextField(blank=True)
    approved_by=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.SET_NULL); approved_at=models.DateTimeField(null=True,blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['-version']; unique_together=[('order','version')]
    def __str__(self): return f'Order {self.order_id} proof v{self.version}'

class ActivityLog(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='activity'); actor=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.SET_NULL)
    action=models.CharField(max_length=100); detail=models.TextField(blank=True); created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['-created_at']
