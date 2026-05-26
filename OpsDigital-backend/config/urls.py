"""
URL configuration for opsDigital backend.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls')),
    path('api/', include('analyses.urls')),
    path('api/', include('reformateur.urls')),
    path('api/', include('production.urls')),
    path('api/', include('atm_merox.urls')),
    path('api/', include('compresseur_k245.urls')),
    path('api/', include('compresseur_k244.urls')),
    path('api/', include('gaz.urls')),
    path('api/', include('mouvement_des_bacs.urls')),
    path('api/', include('tags_ip21.urls')),
    path('api/', include('table_settings.urls')),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
