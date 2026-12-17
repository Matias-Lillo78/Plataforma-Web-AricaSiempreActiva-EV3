from django.urls import path
from . import views

urlpatterns = [
    path('', views.panel_inicio, name='panel'),
    path('certificacion/<int:id>/', views.revisar_certificacion, name='revisar-certificacion'),
    path('certificacion/<int:id>/decidir/', views.decidir_certificacion, name='decidir-certificacion'),
    path('categoria/crear/', views.crear_categoria, name='crear-categoria'),
    path('categoria/<int:id>/eliminar/', views.eliminar_categoria, name='eliminar-categoria'),
    path('estadisticas/', views.estadisticas, name='estadisticas-admin'),
    path('estadisticas/semana/', views.detalle_semana, name='detalle-semana'),
    path('estadisticas/mes/', views.detalle_mes, name='detalle-mes'),
    path('estadisticas/ingresos/', views.detalle_ingresos, name='detalle-ingresos'),
    path('estadisticas/ticket/', views.detalle_ticket, name='detalle-ticket'),
    path('estadisticas/turistas/', views.detalle_turistas, name='detalle-turistas'),
    path('estadisticas/gremios/', views.detalle_gremios, name='detalle-gremios'),
    path('estadisticas/actividades/', views.detalle_actividades, name='detalle-actividades'),
    path('estadisticas/valoraciones/', views.detalle_valoraciones, name='detalle-valoraciones'),
    path('estadisticas/solicitudes/', views.detalle_solicitudes, name='detalle-solicitudes'),
    path('estadisticas/rankings/', views.detalle_rankings, name='detalle-rankings'),
]
