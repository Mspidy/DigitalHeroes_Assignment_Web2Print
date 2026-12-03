from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from .pricing import calculate_price
from .models import Product,Order,Proof,Design

class PricingTests(TestCase):
 def test_volume_discount_applies(self):
  self.assertEqual(calculate_price(2,500,5,5,'Standard')['discount_percent'],Decimal('10'))
 def test_larger_size_increases_price(self):
  small=calculate_price(2,100,5,5,'Standard')['total']; large=calculate_price(2,100,10,10,'Standard')['total']
  self.assertGreater(large,small)

class CustomerIsolationTests(TestCase):
 def setUp(self):
  U=get_user_model(); self.a=U.objects.create_user('customer_a',password='test-pass-123'); self.b=U.objects.create_user('customer_b',password='test-pass-123')
  self.product=Product.objects.create(name='Sticker',slug='sticker',division='labels',base_price=2)
  self.order=Order.objects.create(customer=self.a,product=self.product,quantity=10,unit_price=Decimal('2'),total=Decimal('23.60'))
 def test_customer_cannot_view_another_customer_dashboard_order(self):
  self.client.login(username='customer_b',password='test-pass-123'); response=self.client.get('/dashboard/'); self.assertNotContains(response,'Order #'+str(self.order.pk))
 def test_staff_only_production(self):
  self.client.login(username='customer_a',password='test-pass-123'); response=self.client.get('/production/'); self.assertNotEqual(response.status_code,200)

class InAppAdminTests(TestCase):
 def setUp(self):
  self.staff=get_user_model().objects.create_user('studio_admin',password='test-pass-123',is_staff=True)
  self.customer=get_user_model().objects.create_user('regular_customer',password='test-pass-123')
 def test_admin_workspace_is_in_application(self):
  self.client.login(username='studio_admin',password='test-pass-123')
  response=self.client.get('/admin-panel/')
  self.assertEqual(response.status_code,200)
  self.assertContains(response,'Admin workspace')
 def test_customer_cannot_access_admin_workspace(self):
  self.client.login(username='regular_customer',password='test-pass-123')
  response=self.client.get('/admin-panel/')
  self.assertNotEqual(response.status_code,200)
 def test_django_admin_route_is_not_exposed(self):
  response=self.client.get('/admin/')
  self.assertEqual(response.status_code,404)


class ProofVersionGateTests(TestCase):
 def setUp(self):
  U=get_user_model(); self.customer=U.objects.create_user('proof_customer',password='test-pass-123'); self.staff=U.objects.create_user('proof_staff',password='test-pass-123',is_staff=True)
  self.product=Product.objects.create(name='Proof Sticker',slug='proof-sticker',division='labels',base_price=Decimal('2'))
  self.order=Order.objects.create(customer=self.customer,product=self.product,quantity=10,unit_price=Decimal('2'),total=Decimal('23.60'))
 def test_customer_cannot_approve_superseded_proof(self):
  old=Proof.objects.create(order=self.order,version=1)
  Proof.objects.create(order=self.order,version=2)
  self.client.login(username='proof_customer',password='test-pass-123')
  response=self.client.post(f'/proofs/{old.pk}/approve/')
  self.assertEqual(response.status_code,403)
  old.refresh_from_db(); self.assertFalse(old.approved)
 def test_staff_cannot_generate_files_until_latest_proof_approved(self):
  Proof.objects.create(order=self.order,version=1,approved=True)
  Proof.objects.create(order=self.order,version=2,approved=False)
  self.client.login(username='proof_staff',password='test-pass-123')
  response=self.client.post(f'/production/orders/{self.order.pk}/generate/')
  self.assertEqual(response.status_code,302)
  self.assertFalse(self.order.production_pdf)

class ApprovedProofRenderTests(TestCase):
 def test_renderer_uses_approved_proof_snapshot_and_records_version(self):
  import io, tempfile
  from PIL import Image
  from django.core.files.base import ContentFile
  from django.test import override_settings
  from .services import render_print_files
  U=get_user_model(); customer=U.objects.create_user('render_customer',password='test-pass-123')
  product=Product.objects.create(name='Render Sticker',slug='render-sticker',division='labels',base_price=Decimal('2'),print_dpi=72,bleed_mm=2)
  design=Design.objects.create(customer=customer,product=product,width_cm=5,height_cm=5)
  order=Order.objects.create(customer=customer,product=product,design=design,quantity=10,width_cm=Decimal('5'),height_cm=Decimal('5'),unit_price=Decimal('2'),total=Decimal('23.60'))
  image=Image.new('RGB',(300,300),'yellow'); buff=io.BytesIO(); image.save(buff,format='PNG')
  with tempfile.TemporaryDirectory() as media:
   with override_settings(MEDIA_ROOT=media):
    proof=Proof.objects.create(order=order,version=1,approved=True,approved_by=customer)
    proof.preview.save('approved-v1.png',ContentFile(buff.getvalue()),save=True)
    render_print_files(order)
    order.refresh_from_db()
    self.assertTrue(order.production_png.name)
    self.assertTrue(order.production_pdf.name)
    self.assertEqual(order.production_proof_version,1)
