from django.core.management.base import BaseCommand
from store.models import Product, DesignTemplate
class Command(BaseCommand):
 help='Create the six Digital Heroes sample product divisions.'
 def handle(self,*args,**kwargs):
  rows=[('Custom Vinyl Stickers','labels','Die-cut vinyl stickers for brands and packaging.',2.00,'Standard,Vinyl,Premium'),('Race Event Bib Numbers','race','Personalised race and event number bibs.',3.50,'Standard,Premium'),('MTB Number Boards','mtb','Custom mountain-bike number plates.',8.00,'Standard,Acrylic'),('Custom Business Stamps','stamps','Custom text and logo stamps.',12.00,'Standard,Premium'),('Engraved Trophies','trophies','Personalised award and trophy products.',25.00,'Standard,Acrylic'),('Laser-cut Acrylic Work','laser','Custom laser-cut acrylic and wood products.',15.00,'Acrylic,Wood,Premium')]
  for name,div,desc,price,mats in rows:
   product,_=Product.objects.update_or_create(slug=__import__('django.utils.text',fromlist=['slugify']).slugify(name),defaults={'name':name,'division':div,'description':desc,'base_price':price,'materials':mats,'active':True})
   DesignTemplate.objects.get_or_create(product=product,name='Starter layout',defaults={'description':'Simple editable starter layout','canvas_json':{'version':'5.3.0','objects':[{'type':'textbox','left':220,'top':245,'width':360,'height':70,'text':product.name.upper(),'fontSize':34,'fill':'#111111','fontFamily':'Arial','originX':'left','originY':'top'}]}})
  self.stdout.write(self.style.SUCCESS('Six sample products are ready.'))
