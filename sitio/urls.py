from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('quienes-somos/', views.quienes_somos, name='quienes_somos'),
    path('donde-ir/arica/', views.arica, name='arica'),
    path('donde-ir/valles/', views.valles, name='valles'),
    path('donde-ir/camarones/', views.camarones, name='camarones'),
    path('donde-ir/qhapaq-nan/', views.qhapaq_nan, name='qhapaq-nan'),
    path('donde-ir/altiplano/', views.altiplano, name='altiplano'),
    path('que-hacer/<str:pagina>/', views.que_hacer, name='que-hacer'),
]