from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_client, name='login_client'),
    path('client/', views.client_home, name='client_home'),
    path('logout/', views.logout_client, name='logout_client'),
    path('masini/', views.lista_masini, name='lista_masini'),
    path('masini/<int:id_masina>/', views.redirectionare_masina, name='redirectionare_masina'),
    path('masini/<slug:slug>/', views.detalii_masina, name='detalii_masina'),
    path('inregistrare/', views.inregistrare_client, name='inregistrare_client'),
    path('masini/<int:id_masina>/favorite/',views.toggle_favorit,name='toggle_favorit'),
    path('favorite/',views.lista_favorite,name='lista_favorite'),
    path('solicitarile-mele/',views.solicitarile_mele,name='solicitarile_mele'),
    path('istoric-inchirieri/',views.istoric_inchirieri,name='istoric_inchirieri'),
    path('', views.lista_masini, name='home'),
    path('masini/<slug:slug>/solicitare/',views.solicitare_inchiriere,name='solicitare_inchiriere'),
    path('inchiriere/<int:id_inchiriere>/plateste/',views.initiaza_plata,name='initiaza_plata'),
    path('plata/succes/',views.plata_succes, name='plata_succes'),
    path('plata/anulata/',views.plata_anulata,name='plata_anulata'),
    path('webhook/stripe/',views.webhook_stripe,name='webhook_stripe'),
    path('angajat/', views.panou_angajat, name='panou_angajat'),
    path('angajat/inchirieri/', views.angajat_inchirieri, name='angajat_inchirieri'),
    path('angajat/status-inchirieri/', views.angajat_status_inchirieri, name='angajat_status_inchirieri'),
    path('angajat/plati/', views.angajat_plati, name='angajat_plati'),
]