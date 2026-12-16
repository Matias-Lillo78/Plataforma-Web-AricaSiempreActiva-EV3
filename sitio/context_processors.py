from django.conf import settings


def carto_key(request):
    return {'CARTO_KEY': settings.CARTO_KEY}
