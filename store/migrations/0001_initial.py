# Generated manually for the starter project so `python manage.py migrate` creates all tables.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Product', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('name', models.CharField(max_length=140)), ('slug', models.SlugField(blank=True, unique=True)),
            ('division', models.CharField(choices=[('labels','Labels & Stickers'),('race','Race & Event Numbers'),('mtb','MTB Boards'),('stamps','Stamps'),('trophies','Trophies'),('laser','Laser-cut Work')],max_length=20)),
            ('description', models.TextField(blank=True)), ('base_price', models.DecimalField(decimal_places=2,default=5,max_digits=10)),
            ('unit_label', models.CharField(default='piece',max_length=30)), ('active', models.BooleanField(default=True)),
            ('image', models.ImageField(blank=True,null=True,upload_to='products/')),
            ('min_width_cm', models.DecimalField(decimal_places=2,default=1,max_digits=7)), ('max_width_cm', models.DecimalField(decimal_places=2,default=100,max_digits=7)),
            ('min_height_cm', models.DecimalField(decimal_places=2,default=1,max_digits=7)), ('max_height_cm', models.DecimalField(decimal_places=2,default=100,max_digits=7)),
            ('materials', models.CharField(default='Standard,Vinyl,Premium',max_length=300)), ('bleed_mm', models.PositiveSmallIntegerField(default=3)),
            ('print_dpi', models.PositiveSmallIntegerField(default=300)), ('created_at', models.DateTimeField(auto_now_add=True)),
        ], options={'ordering':['division','name']}),
        migrations.CreateModel(name='Design', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')), ('name',models.CharField(default='Untitled design',max_length=140)),
            ('canvas_json',models.JSONField(blank=True,default=dict)), ('artwork',models.FileField(blank=True,upload_to='artwork/')), ('preview',models.ImageField(blank=True,upload_to='design_previews/')),
            ('width_cm',models.DecimalField(decimal_places=2,default=5,max_digits=7)), ('height_cm',models.DecimalField(decimal_places=2,default=5,max_digits=7)),
            ('created_at',models.DateTimeField(auto_now_add=True)), ('updated_at',models.DateTimeField(auto_now=True)),
            ('customer',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='designs',to=settings.AUTH_USER_MODEL)),
            ('product',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to='store.product')),
        ]),
        migrations.CreateModel(name='DesignTemplate', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')), ('name',models.CharField(max_length=140)),
            ('description',models.CharField(blank=True,max_length=255)), ('canvas_json',models.JSONField(blank=True,default=dict)), ('active',models.BooleanField(default=True)), ('created_at',models.DateTimeField(auto_now_add=True)),
            ('product',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='templates',to='store.product')),
        ], options={'ordering':['product__name','name']}),
        migrations.CreateModel(name='Order', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')), ('quantity',models.PositiveIntegerField(default=100)),
            ('width_cm',models.DecimalField(decimal_places=2,default=5,max_digits=7)), ('height_cm',models.DecimalField(decimal_places=2,default=5,max_digits=7)),
            ('material',models.CharField(default='Standard',max_length=80)), ('orientation',models.CharField(default='Portrait',max_length=20)), ('configuration',models.JSONField(blank=True,default=dict)),
            ('unit_price',models.DecimalField(decimal_places=2,max_digits=10)), ('discount_percent',models.DecimalField(decimal_places=2,default=0,max_digits=5)),
            ('subtotal',models.DecimalField(decimal_places=2,default=0,max_digits=12)), ('tax_amount',models.DecimalField(decimal_places=2,default=0,max_digits=12)), ('total',models.DecimalField(decimal_places=2,max_digits=12)),
            ('status',models.CharField(choices=[('quote','Quote'),('order','Order'),('artwork','Artwork'),('proof','Proof'),('production','Production'),('completed','Completed'),('cancelled','Cancelled')],default='quote',max_length=20)),
            ('payment_status',models.CharField(choices=[('pending','Pending'),('demo_paid','Demo paid'),('paid','Paid'),('failed','Failed'),('refunded','Refunded')],default='pending',max_length=20)),
            ('production_pdf',models.FileField(blank=True,upload_to='production/')), ('production_png',models.FileField(blank=True,upload_to='production/')), ('invoice_pdf',models.FileField(blank=True,upload_to='invoices/')),
            ('csv_source',models.FileField(blank=True,upload_to='variable_data/')), ('csv_output',models.FileField(blank=True,upload_to='variable_data/output/')), ('csv_zip',models.FileField(blank=True,upload_to='variable_data/output/')),
            ('created_at',models.DateTimeField(auto_now_add=True)), ('updated_at',models.DateTimeField(auto_now=True)),
            ('customer',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='print_orders',to=settings.AUTH_USER_MODEL)),
            ('design',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to='store.design')),
            ('product',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to='store.product')),
        ], options={'ordering':['-created_at']}),
        migrations.CreateModel(name='Proof', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')), ('version',models.PositiveIntegerField()), ('file',models.FileField(blank=True,upload_to='proofs/')),
            ('preview',models.ImageField(blank=True,upload_to='proof_previews/')), ('approved',models.BooleanField(default=False)), ('change_request',models.TextField(blank=True)),
            ('approved_at',models.DateTimeField(blank=True,null=True)), ('created_at',models.DateTimeField(auto_now_add=True)),
            ('approved_by',models.ForeignKey(blank=True,null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),
            ('order',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='proofs',to='store.order')),
        ], options={'ordering':['-version'],'unique_together':{('order','version')}}),
        migrations.CreateModel(name='ActivityLog', fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')), ('action',models.CharField(max_length=100)), ('detail',models.TextField(blank=True)), ('created_at',models.DateTimeField(auto_now_add=True)),
            ('actor',models.ForeignKey(null=True,on_delete=django.db.models.deletion.SET_NULL,to=settings.AUTH_USER_MODEL)),
            ('order',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='activity',to='store.order')),
        ], options={'ordering':['-created_at']}),
    ]
