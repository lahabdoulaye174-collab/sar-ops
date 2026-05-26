from django.urls import path
from . import views

urlpatterns = [
    path('table-settings/', views.get_settings, name='table-settings-get'),
    path('table-settings/save/', views.save_settings, name='table-settings-save'),
    path('renommage/', views.get_renommage, name='renommage-get'),
    path('renommage/save/', views.save_renommage, name='renommage-save'),
]
