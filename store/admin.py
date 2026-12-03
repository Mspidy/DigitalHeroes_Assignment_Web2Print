from django.contrib import admin
from .models import Product,Order,Design,DesignTemplate,Proof,ActivityLog
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin): list_display=('name','division','base_price','active'); list_filter=('division','active'); prepopulated_fields={'slug':('name',)}
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin): list_display=('id','customer','product','quantity','total','status','payment_status','created_at'); list_filter=('status','payment_status','product__division'); search_fields=('customer__username','customer__email','id')
admin.site.register([Design,DesignTemplate,Proof,ActivityLog])
