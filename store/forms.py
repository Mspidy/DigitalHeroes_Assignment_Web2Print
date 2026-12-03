from django import forms
from django.contrib.auth import get_user_model
from .models import Order, Design, Product, DesignTemplate

class OrderForm(forms.ModelForm):
    class Meta:
        model=Order
        fields=['quantity','width_cm','height_cm','material','orientation']
        widgets={'quantity':forms.NumberInput(attrs={'min':1}), 'width_cm':forms.NumberInput(attrs={'step':'0.01'}), 'height_cm':forms.NumberInput(attrs={'step':'0.01'})}

class DesignForm(forms.ModelForm):
    class Meta:
        model=Design
        fields=['name','artwork','width_cm','height_cm']

class AdminProductForm(forms.ModelForm):
    class Meta:
        model=Product
        fields=['name','slug','division','description','base_price','unit_label','active','image','min_width_cm','max_width_cm','min_height_cm','max_height_cm','materials','bleed_mm','print_dpi']
        widgets={'description':forms.Textarea(attrs={'rows':4}), 'materials':forms.TextInput(attrs={'placeholder':'Standard,Vinyl,Premium'})}

class AdminTemplateForm(forms.ModelForm):
    class Meta:
        model=DesignTemplate
        fields=['product','name','description','canvas_json','active']

User=get_user_model()
class AdminUserForm(forms.ModelForm):
    class Meta:
        model=User
        fields=['first_name','last_name','email','is_active','is_staff']
