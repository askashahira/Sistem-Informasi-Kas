from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from kas import views

urlpatterns = [
    path('django-admin/', admin.site.urls),

    # Public
    path('', views.landing, name='landing'),
    path('departemen/<int:pk>/', views.departemen_detail, name='departemen_detail'),
    path('riwayat/', views.riwayat_transaksi, name='riwayat_transaksi'),

    # Auth
    path('admin-panel/login/', views.admin_login, name='admin_login'),
    path('admin-panel/logout/', views.admin_logout, name='admin_logout'),

    # Dashboard
    path('admin-panel/', views.admin_dashboard, name='admin_dashboard'),

    # Profil
    path('admin-panel/profil/', views.profil_saya, name='profil_saya'),

    # Transaksi
    path('admin-panel/transaksi/', views.transaksi_list, name='transaksi_list'),
    path('admin-panel/transaksi/tambah/', views.transaksi_create, name='transaksi_create'),
    path('admin-panel/transaksi/<int:pk>/', views.transaksi_detail, name='transaksi_detail'),
    path('admin-panel/transaksi/<int:pk>/edit/', views.transaksi_edit, name='transaksi_edit'),
    path('admin-panel/transaksi/<int:pk>/hapus/', views.transaksi_delete, name='transaksi_delete'),

    # Program Kerja
    path('admin-panel/proker/', views.proker_list, name='proker_list'),
    path('admin-panel/proker/tambah/', views.proker_create, name='proker_create'),
    path('admin-panel/proker/<int:pk>/edit/', views.proker_edit, name='proker_edit'),
    path('admin-panel/proker/<int:pk>/hapus/', views.proker_delete, name='proker_delete'),

    # Departemen
    path('admin-panel/departemen/', views.departemen_admin_list, name='departemen_admin_list'),
    path('admin-panel/departemen/tambah/', views.departemen_admin_create, name='departemen_admin_create'),
    path('admin-panel/departemen/<int:pk>/edit/', views.departemen_admin_edit, name='departemen_admin_edit'),
    path('admin-panel/departemen/<int:pk>/hapus/', views.departemen_admin_delete, name='departemen_admin_delete'),

    # Users
    path('admin-panel/users/', views.user_list, name='user_list'),
    path('admin-panel/users/tambah/', views.user_create, name='user_create'),
    path('admin-panel/users/<int:pk>/edit/', views.user_edit, name='user_edit'),
    path('admin-panel/users/<int:pk>/hapus/', views.user_delete, name='user_delete'),

    # Export
    path('admin-panel/export/pdf/', views.export_pdf, name='export_pdf'),
    path('admin-panel/export/excel/', views.export_excel, name='export_excel'),

    # AJAX
    path('api/proker-by-dep/', views.get_proker_by_dep, name='get_proker_by_dep'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)