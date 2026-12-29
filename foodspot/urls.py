
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView


urlpatterns = [
    path('admin/', admin.site.urls),

    # Products application
    path('', include('products.urls')),

    # Language selection
    path('i18n/', include('django.conf.urls.i18n')),

    # Accounts application
    path('accounts/', include('accounts.urls')),

    # Orders API
    path('api/orders/', include('orders.urls')),

    # Products API
    path('api/', include('products.urls')),

    # Reservations application
    path('reservations/', include('reservations.urls')),
   
    # Owner Dashboard
    path('dashboard/', include('dashboard.urls')),

    path('contact/', include('contact.urls')),

    # Legal pages
    path(
        'privacy-policy/',
        TemplateView.as_view(
            template_name='legal/privacy_policy.html'
        ),
        name='privacy_policy'
    ),

    path(
        'terms-and-conditions/',
        TemplateView.as_view(
            template_name='legal/terms_conditions.html'
        ),
        name='terms_conditions'
    ),

    path(
        'cookie-policy/',
        TemplateView.as_view(
            template_name='legal/cookie_policy.html'
        ),
        name='cookie_policy'
    ),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )
