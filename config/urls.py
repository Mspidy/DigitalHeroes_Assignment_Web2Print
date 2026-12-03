from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

# All day-to-day administrator work lives inside the Digital Heroes application.
# Django's built-in admin route is intentionally not exposed as the business UI.
urlpatterns = [path('', include('store.urls'))] + (static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) if settings.DEBUG else [])
