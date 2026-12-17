from django.db.models import Q
from django.contrib import messages
from django.shortcuts import render, redirect
from django.http import Http404
from .forms import SuscriptorForm
from gremios.models import Gremio
from catalogo.models import Categoria, Actividad

# Create your views here.
def home(request):
    form = SuscriptorForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, '¡Gracias por suscribirte!')
            return redirect('home')
        else:
            messages.error(request, 'Ese correo no es válido o ya está suscrito.')

    # Actividades activas que tienen dónde mostrarse en el mapa
    # (su propia ubicación, o si no marcaron una, la del local del gremio)
    actividades = (
        Actividad.objects.filter(estado='Activa')
        .filter(
            (Q(latitud__isnull=False) & Q(longitud__isnull=False))
            | (Q(gremio__latitud__isnull=False) & Q(gremio__longitud__isnull=False))
        )
        .select_related('gremio')
        .prefetch_related('categorias')
        .order_by('fecha', 'hora')
    )
    # en el mapa solo salen los locales de gremios verificados
    locales = Gremio.objects.filter(
        latitud__isnull=False, longitud__isnull=False,
        certificacion__estado_solicitud='Aprobada',
    ).distinct()
    categorias = Categoria.objects.all()
    return render(request, 'sitio/home.html', {
        'form': form,
        'actividades': actividades,
        'locales': locales,
        'categorias': categorias,
        'bloques_horario': Actividad.BLOQUES_HORARIO,
    })

def quienes_somos(request):
    equipo = [
        {'iniciales': 'GB', 'nombre': 'Gigliola Bongiorno Farias', 'cargo': 'Ejecutiva de Competitividad', 'institucion': 'Corfo'},
        {'iniciales': 'FR', 'nombre': 'Franco Rojas Carreño', 'cargo': 'Coordinador', 'institucion': 'Programa “Arica Siempre Activa”'},
        {'iniciales': 'JM', 'nombre': 'Javiera Martínez', 'cargo': 'Profesional de Apoyo', 'institucion': 'Programa “Arica Siempre Activa”'},
    ]

    grupos = [
        {
            'titulo': 'Sector Público',
            'aliados': [
                {'nombre': 'Municipalidad de Arica', 'logo': 'muni-arica.png'},
                {'nombre': 'Municipalidad de Camarones', 'logo': 'muni-camarones.png'},
                {'nombre': 'Corporación Municipal Costa Chinchorro', 'logo': 'costa-chinchorro.png'},
                {'nombre': 'Sernatur', 'logo': 'sernatur.png'},
                {'nombre': 'Corporación Municipal Chinchorro', 'logo': 'corp-chinchorro.png'},
                {'nombre': 'Chinchorro Marka', 'logo': 'chinchorro-marka.png'},
            ],
        },
        {
            'titulo': 'Sector Privado',
            'aliados': [
                {'nombre': 'Cámara de Turismo y Comercio Camarones', 'logo': 'camara-camarones.png'},
                {'nombre': 'Cámara de Comercio, Industria, Servicios y Turismo de Arica', 'logo': 'camara-arica.png'},
                {'nombre': 'Orange Travel', 'logo': 'orange-travel.png'},
                {'nombre': 'Lynn Tour', 'logo': 'lynn-tour.png'},
                {'nombre': 'Raíces Andinas', 'logo': 'raices-andinas.png'},
                {'nombre': 'Turismo Chogña', 'logo': 'turismo-chogna.png'},
                {'nombre': 'Norte Outdoor', 'logo': 'norte-outdoor.png'},
                {'nombre': 'TRA Eventos Deportivos', 'logo': 'tra.png'},
                {'nombre': 'Todo Arica Tours', 'logo': 'todo-arica.png'},
                {'nombre': 'Arica Convention Bureau', 'logo': 'arica-convention.png'},
                {'nombre': 'CapTour Qhapaq Ñan', 'logo': 'captour.png'},
                {'nombre': 'Ubiavis Birdwatching', 'logo': 'ubiavis.png'},
                {'nombre': 'Guías de Turismo Arica y Parinacota', 'logo': 'guias.png'},
                {'nombre': 'Escuela de Surf Arica', 'logo': 'escuela-surf.png'},
                {'nombre': 'Sport XV', 'logo': 'sport-xv.png'},
                {'nombre': 'Unión Flopos', 'logo': 'union-flopos.png'},
            ],
        },
        {
            'titulo': 'Comunidad',
            'aliados': [
                {'nombre': 'Arica Activa Fundación', 'logo': 'arica-activa.png'},
                {'nombre': 'Tortu Arica ONG', 'logo': 'tortu-arica.png'},
                {'nombre': 'Observadores de Aves Arica y Parinacota', 'logo': 'observadores-aves.png'},
                {'nombre': 'Salvemos Chinchorro', 'logo': 'salvemos-chinchorro.png'},
                {'nombre': 'ONG AUPM', 'logo': 'ong-aupm.png'},
                {'nombre': 'Comité Ambiental Comunal', 'logo': 'comite-ambiental.png'},
            ],
        },
    ]

    comite = [
        {'nombre': 'Corfo', 'logo': 'corfo.png', 'url': 'https://www.corfo.cl', 'dominio': 'corfo.cl'},
        {'nombre': 'Sernatur', 'logo': 'sernatur.png', 'url': 'https://www.sernatur.cl', 'dominio': 'sernatur.cl'},
        {'nombre': 'Municipalidad de Arica', 'logo': 'muni-arica.png', 'url': 'https://www.muniarica.cl', 'dominio': 'muniarica.cl'},
        {'nombre': 'Municipalidad de Camarones', 'logo': 'muni-camarones.png', 'url': 'https://www.municamarones.cl', 'dominio': 'municamarones.cl'},
        {'nombre': 'Costa Chinchorro', 'logo': 'costa-chinchorro.png', 'url': 'https://www.costachinchorro.cl', 'dominio': 'costachinchorro.cl'},
        {'nombre': 'Orange Travel', 'logo': 'orange-travel.png', 'url': 'https://www.orangetravel.cl', 'dominio': 'orangetravel.cl'},
        {'nombre': 'Guías de Turismo Arica y Parinacota', 'logo': 'guias.png', 'url': 'https://facebook.com/guiasdearicayparinacota', 'dominio': 'Facebook'},
        {'nombre': 'Observadores de Aves', 'logo': 'observadores-aves.png', 'url': 'https://humedaldearica.cl/', 'dominio': 'humedaldearica.cl'},
    ]

    return render(request, 'sitio/quienes_somos.html', {
        'equipo': equipo,
        'grupos': grupos,
        'comite': comite,
    })


def arica(request):
    # informacion fija de la pagina (no se guarda en la base de datos)
    playas = [
        {
            'id': 'laucho', 'nombre': 'Playa El Laucho', 'sector': 'Sector sur', 'apta': True,
            'foto': 'sitio/img/destinos/laucho.jpg',
            'texto': 'Al pie del Morro y a 10 minutos del centro. Aguas tranquilas y cálidas, ideal para ir en familia.',
            'etiquetas': ['Familias', 'Baño', 'Restaurantes'],
            'llegar': 'Por la costanera sur, a 10 minutos del centro.',
            'hacer': 'Bañarse, tomar sol y recorrer la costanera.',
        },
        {
            'id': 'lisera', 'nombre': 'Playa La Lisera', 'sector': 'Sector sur', 'apta': True,
            'foto': 'sitio/img/destinos/lisera.jpg',
            'texto': 'Bahía en forma de herradura con aguas calmas y poco profundas, a 15 minutos del centro.',
            'etiquetas': ['Niños', 'Aguas calmas', 'Paseo costero'],
            'llegar': 'Siguiendo la costanera sur, pasando El Laucho.',
            'hacer': 'Baño tranquilo, picnic y caminatas por el borde costero.',
        },
        {
            'id': 'chinchorro', 'nombre': 'Playa Chinchorro', 'sector': 'Sector norte', 'apta': True,
            'foto': 'sitio/img/destinos/chinchorro.jpg',
            'texto': 'La playa más extensa de la ciudad, con paseo peatonal, deportes acuáticos y grandes atardeceres.',
            'etiquetas': ['Deportes acuáticos', 'Atardeceres', 'Paseo peatonal'],
            'llegar': 'Hacia el norte por la costanera, a 10 minutos del centro.',
            'hacer': 'Bodyboard, kayak, paseos y comida frente al mar.',
        },
        {
            'id': 'machas', 'nombre': 'Playa Las Machas', 'sector': 'Sector norte', 'apta': False,
            'foto': 'sitio/img/destinos/machas.jpg',
            'texto': 'Playa de oleaje fuerte entre Chinchorro y el humedal del río Lluta. Ideal para surf y caminatas.',
            'etiquetas': ['Surf', 'Bodyboard', 'Ciclovía'],
            'llegar': 'Al norte de Playa Chinchorro, siguiendo la costanera.',
            'hacer': 'Surf, bodyboard, trekking y ciclismo junto al mar.',
        },
    ]
    # cada lugar tiene un resumen y unos pocos datos practicos que se ven con "Ver mas"
    lugares = [
        {'id': 'humedal', 'nombre': 'Humedal del río Lluta', 'icono': 'bi-binoculars', 'color': 'icono-azul',
         'texto': 'Santuario de la naturaleza en la desembocadura del río Lluta, ideal para observar aves.',
         'etiquetas': ['Aves', 'Naturaleza'],
         'datos': [
             ('bi-signpost-2', 'Cómo llegar', 'A 10 km al norte del centro, pasando Playa Las Machas.'),
             ('bi-tree', 'Fauna', 'Más de 150 especies de aves llegan a descansar y alimentarse.'),
         ]},
        {'id': 'anzota', 'nombre': 'Cuevas de Anzota', 'icono': 'bi-signpost-split', 'color': 'icono-amarillo',
         'texto': 'Sendero costero al sur de la ciudad, entre cuevas y formaciones rocosas frente al mar.',
         'etiquetas': ['Trekking', 'Fotografía'],
         'datos': [
             ('bi-signpost-2', 'Cómo llegar', 'A 10 km al sur del Morro, unos 20 minutos en auto.'),
             ('bi-ticket-perforated', 'Entrada', 'Gratuita. Lleva agua y protégete del sol.'),
             ('bi-hourglass-split', 'Historia', 'Fue hogar de la cultura Chinchorro hace miles de años.'),
         ]},
        {'id': 'morro', 'nombre': 'Morro de Arica', 'icono': 'bi-flag', 'color': 'icono-coral',
         'texto': 'El mirador con la mejor vista de la ciudad. En la cima está el Museo Histórico y de Armas.',
         'etiquetas': ['Historia', 'Mirador'],
         'datos': [
             ('bi-clock', 'Horario', 'Abierto las 24 horas, entrada liberada. Museo de 10:00 a 20:00 h.'),
             ('bi-hourglass-split', 'Historia', 'Escenario de la Batalla de Arica, el 7 de junio de 1880.'),
         ]},
        {'id': 'centro', 'nombre': 'Centro de Arica', 'icono': 'bi-buildings', 'color': 'icono-azul',
         'texto': 'La Catedral San Marcos, la Ex Aduana y el paseo peatonal 21 de Mayo.',
         'etiquetas': ['Patrimonio', 'Comercio'],
         'datos': [
             ('bi-water', 'Muelle pesquero', 'Botes de colores, lobos marinos y pescado fresco.'),
             ('bi-bank', 'Edificios históricos', 'Catedral San Marcos y Ex Aduana, frente a la plaza.'),
             ('bi-bag', 'Comercio', 'Tiendas y cafés en el paseo 21 de Mayo.'),
         ]},
        {'id': 'poblado', 'nombre': 'Poblado Artesanal', 'icono': 'bi-palette', 'color': 'icono-amarillo',
         'texto': 'Réplica de un pueblo altiplánico con talleres y venta de artesanía local.',
         'etiquetas': ['Artesanía', 'Cultura'],
         'datos': [
             ('bi-house', 'Inspirado en', 'El pueblo de Parinacota: plaza, iglesia y casas de barro y paja.'),
             ('bi-scissors', 'Talleres', 'Textiles, cerámica, cuero y orfebrería hechos por artesanos.'),
         ]},
    ]
    return render(request, 'sitio/arica.html', {'playas': playas, 'lugares': lugares})


def valles(request):
    # cada valle tiene un resumen y sus imperdibles (foto, nombre y una linea)
    carpeta = 'sitio/img/destinos/valles/'
    valles = [
        {
            'id': 'azapa', 'nombre': 'Valle de Azapa', 'frase': 'Tierra blanda', 'foto': carpeta + 'azapa.jpg',
            'texto': 'El valle más cercano a la ciudad. Famoso por la aceituna de Azapa, sus geoglifos y la cultura Chinchorro.',
            'etiquetas': ['Aceitunas', 'Arqueología', 'Museo'],
            'llegar': 'A 15 minutos del centro por la ruta A-27.',
            'imperdibles': [
                (carpeta + 'saran.jpg', 'Circuito arqueológico Sarañ Purina', 'Geoglifos y sitios arqueológicos a lo largo del valle.'),
                (carpeta + 'museo.jpg', 'Museo Arqueológico San Miguel de Azapa', 'Guarda las momias Chinchorro, las más antiguas del mundo.'),
                (carpeta + 'picaflor.jpg', 'Santuario del Picaflor', 'Jardín donde se pueden ver picaflores de cerca.'),
            ],
        },
        {
            'id': 'lluta', 'nombre': 'Valle de Lluta', 'frase': 'Geoglifos y tradición', 'foto': carpeta + 'lluta.jpg',
            'texto': 'Valle agrícola camino al altiplano, con geoglifos milenarios, pueblos tradicionales y el famoso choclo lluteño.',
            'etiquetas': ['Geoglifos', 'Pueblos', 'Tren'],
            'llegar': 'Por la Ruta 11, camino a Putre.',
            'imperdibles': [
                (carpeta + 'rosario.jpg', 'Petroglifos de Rosario', 'Rocas talladas con figuras de animales y personas.'),
                (carpeta + 'molinos.jpg', 'Pueblo de Molinos', 'Pequeño pueblo rural rodeado de cultivos.'),
                (carpeta + 'colcas.jpg', 'Colcas de Huaylacán', 'Antiguas bodegas usadas para guardar alimentos.'),
                (carpeta + 'geoglifos.jpg', 'Geoglifos de Lluta', 'Figuras de llamas y personas en los cerros, visibles desde la ruta.'),
                (carpeta + 'poconchile.jpg', 'Poconchile', 'Pueblo con una de las iglesias más antiguas de la región.'),
                (carpeta + 'tren.jpg', 'Tren turístico FCALP', 'Paseo por el valle en el antiguo ferrocarril Arica–La Paz.'),
            ],
        },
        {
            'id': 'chaca', 'nombre': 'Valle de Chaca', 'frase': 'El refugio del colibrí', 'foto': carpeta + 'chaca.jpg',
            'texto': 'Valle al sur de Arica y hogar del picaflor de Arica, el ave más amenazada de Chile.',
            'etiquetas': ['Aves', 'Naturaleza'],
            'llegar': 'Al sur de la ciudad por la Ruta 5.',
            'imperdibles': [
                (carpeta + 'monumento.jpg', 'Monumento Natural Picaflor de Arica', 'Área protegida para cuidar al picaflor de Arica.'),
            ],
        },
    ]
    return render(request, 'sitio/valles.html', {'valles': valles})


def camarones(request):
    # zonas ordenadas del mar a la cordillera; los imperdibles van como etiquetas
    carpeta = 'sitio/img/destinos/camarones/'
    zonas = [
        {
            'id': 'caleta', 'nombre': 'Caleta Camarones', 'frase': 'Un viaje al pasado milenario', 'foto': carpeta + 'caleta.jpg',
            'texto': 'Donde el río Camarones llega al mar. Aquí vivió la cultura Chinchorro hace miles de años.',
            'llegar': 'A poco menos de 2 horas de Arica.',
            'imperdibles': ['Desembocadura del río', 'Muelle pesquero', 'Cultura Chinchorro'],
        },
        {
            'id': 'cuya', 'nombre': 'Cuya', 'frase': 'La puerta de entrada a la región', 'foto': carpeta + 'cuya.jpg',
            'texto': 'Parada obligada en la ruta por su control fronterizo, su comida casera y el mural de la cultura Chinchorro.',
            'llegar': 'Por la Ruta 5, al sur de Arica.',
            'imperdibles': ['Mural Cultura Chinchorro', 'Comida casera'],
        },
        {
            'id': 'valle', 'nombre': 'Valle de Camarones', 'frase': 'Paisajes de gran contraste', 'foto': carpeta + 'valle.jpg',
            'texto': 'Cerros de colores y quebradas verdes donde se cultiva maíz, cebolla, ajo y alfalfa.',
            'llegar': 'Desde Cuya, siguiendo el río hacia el interior.',
            'imperdibles': ['Hacienda Cuartel Viejo', 'Petroglifos de Huancarane y Taltape', 'Pueblo de Pachica', 'Pueblo de Esquiña'],
        },
        {
            'id': 'codpa', 'nombre': 'Valle de Codpa', 'frase': 'Un oasis en el desierto', 'foto': carpeta + 'codpa.jpg',
            'texto': 'Valle de clima templado conocido por su vino pintatani, sus frutas y sus iglesias antiguas.',
            'llegar': 'A 105 km de Arica, en la quebrada de Vítor.',
            'imperdibles': ['Vino pintatani', 'Iglesias y templos', 'Frutas del valle'],
        },
        {
            'id': 'altiplano', 'nombre': 'Altiplano de Camarones', 'frase': 'Biodiversidad única', 'foto': carpeta + 'altiplano.jpg',
            'texto': 'Bofedales, lagunas y pueblos andinos sobre los 4.000 metros, con llamas, alpacas y vicuñas.',
            'llegar': 'En la parte alta de la comuna, camino a la cordillera.',
            'imperdibles': ['Pueblo de Parcohaylla', 'Laguna Roja'],
        },
    ]
    return render(request, 'sitio/camarones.html', {'zonas': zonas})


def qhapaq_nan(request):
    # pueblos del camino del inca en la region
    carpeta = 'sitio/img/destinos/qhapaq/'
    paradas = [
        {
            'nombre': 'Zapahuira', 'frase': 'Milenario lugar de descanso', 'foto': carpeta + 'zapahuira.jpg',
            'texto': 'Tambo inca donde descansaban los chasquis y las caravanas que recorrían el camino.',
            'etiquetas': ['Tambo inca', 'Patrimonio'],
        },
        {
            'nombre': 'Socoroma', 'frase': 'Magia y costumbres', 'foto': carpeta + 'socoroma.jpg',
            'texto': 'Pueblo de terrazas de cultivo, famoso por su orégano y su iglesia de San Francisco de Asís.',
            'etiquetas': ['3.060 msnm', 'Orégano'],
        },
        {
            'nombre': 'Putre', 'frase': 'Maravíllate desde las alturas', 'foto': carpeta + 'putre.jpg',
            'texto': 'Capital de la provincia de Parinacota y base para conocer el altiplano.',
            'etiquetas': ['3.500 msnm', 'A 145 km de Arica'],
        },
        {
            'nombre': 'Belén', 'frase': 'Belleza colonial', 'foto': carpeta + 'belen.jpg',
            'texto': 'Pueblo fundado por españoles, con iglesias coloniales y vestigios incas en sus alrededores.',
            'etiquetas': ['3.240 msnm', 'Iglesias coloniales'],
        },
        {
            'nombre': 'Tignamar', 'frase': 'Costumbres y tradiciones', 'foto': carpeta + 'tignamar.jpg',
            'texto': 'Pueblo andino fundado dos veces, que conserva la iglesia de la Virgen de la Asunción.',
            'etiquetas': ['3.200 msnm', 'Tradiciones'],
        },
    ]
    return render(request, 'sitio/qhapaq_nan.html', {'paradas': paradas})


def altiplano(request):
    carpeta = 'sitio/img/destinos/altiplano/'
    lugares = [
        {
            'nombre': 'Parque Nacional Lauca', 'frase': 'El tesoro natural del extremo norte', 'foto': carpeta + 'lauca.jpg',
            'texto': 'Volcanes nevados, bofedales y el lago Chungará, uno de los lagos más altos del mundo.',
            'etiquetas': ['Lago Chungará', 'Volcán Parinacota', 'Bofedales'],
        },
        {
            'nombre': 'Reserva Nacional Las Vicuñas', 'frase': 'Postales increíbles', 'foto': carpeta + 'vicunas.jpg',
            'texto': 'Más de 200 mil hectáreas que protegen a la vicuña y a la fauna del altiplano.',
            'etiquetas': ['Vicuñas', 'Fauna andina'],
        },
        {
            'nombre': 'Salar de Surire', 'frase': 'Majestuosidad del altiplano', 'foto': carpeta + 'surire.jpg',
            'texto': 'Monumento natural sobre los 4.000 metros, con flamencos y aguas termales.',
            'etiquetas': ['Flamencos', 'Termas de Polloquere'],
        },
        {
            'nombre': 'Visviri', 'frase': 'Donde desaparecen las fronteras', 'foto': carpeta + 'visviri.jpg',
            'texto': 'El pueblo más al norte de Chile, en la frontera con Perú y Bolivia.',
            'etiquetas': ['Hito Tripartito', '4.069 msnm'],
        },
    ]
    # consejos para la altura
    consejos = [
        ('bi-graph-up-arrow', 'Sube de a poco', 'Pasa una noche en Putre para acostumbrarte a la altura.'),
        ('bi-droplet', 'Hidrátate', 'Toma harta agua y come liviano para evitar el apunamiento.'),
        ('bi-thermometer-snow', 'Ropa abrigada', 'Las noches son muy frías, incluso en verano.'),
        ('bi-sun', 'Bloqueador', 'En la altura el sol quema mucho más.'),
    ]
    return render(request, 'sitio/altiplano.html', {'lugares': lugares, 'consejos': consejos})


def que_hacer(request, pagina):
    # cada pagina junta dos temas (ej: aventura y deporte) y usa la misma plantilla
    paginas = {
        'aventura-deporte': {
            'titulo': 'Aventura y Deporte', 'frase': 'Vívelo todo el año, del mar a la cordillera.',
            'foto': 'sitio/img/destinos/machas.jpg',
            'temas': [
                {
                    'id': 'aventura', 'nombre': 'Aventura', 'icono': 'bi-compass', 'color': 'icono-coral',
                    'texto': 'Desierto, mar y montaña: una región para explorar a tu ritmo.',
                    'tarjetas': [
                        ('bi-water', 'Borde costero', 'Kayak, snorkel y trekking hasta las Cuevas de Anzota.'),
                        ('bi-bicycle', 'Valles', 'Rutas en bicicleta entre cultivos, geoglifos y pueblos.'),
                        ('bi-image-alt', 'Poblados y paisajes', 'Trekking en la precordillera, termas y miradores del altiplano.'),
                    ],
                },
                {
                    'id': 'deporte', 'nombre': 'Deporte', 'icono': 'bi-trophy', 'color': 'icono-azul',
                    'texto': 'El buen clima permite practicar deportes al aire libre durante todo el año.',
                    'tarjetas': [
                        ('bi-tsunami', 'Surf', 'Olas de nivel mundial como "El Gringo" y escuelas para principiantes.'),
                        ('bi-wind', 'Parapente', 'Vuelos sobre la costa gracias a los vientos constantes.'),
                        ('bi-life-preserver', 'Pesca', 'Pesca deportiva desde los roqueríos y en alta mar.'),
                        ('bi-signpost-split', 'Trekking', 'Senderos en la costa, los valles y el altiplano.'),
                        ('bi-dribbble', 'Deporte en la playa', 'Vóleibol, fútbol y ciclovías en el borde costero.'),
                    ],
                },
            ],
        },
        'cultura-carnaval': {
            'titulo': 'Cultura y Carnaval', 'frase': 'Colores, ritmos y tradiciones andinas.',
            'foto': 'sitio/img/que_hacer/cultura_carnaval.jpg',
            'temas': [
                {
                    'id': 'cultura', 'nombre': 'Cultura', 'icono': 'bi-bank', 'color': 'icono-amarillo',
                    'texto': 'La cercanía con Perú y Bolivia y la herencia aymara y quechua se ven en cada tradición.',
                    'tarjetas': [
                        ('bi-people', 'Costumbres', 'Fiestas patronales y celebraciones de los pueblos andinos.'),
                        ('bi-music-note-beamed', 'Música y bailes', 'Ritmos andinos, bandas de bronce y lakitas.'),
                        ('bi-palette', 'Arte de los pueblos', 'Tejidos, cerámica y artesanía hecha a mano.'),
                        ('bi-hourglass-split', 'Cultura Chinchorro', 'Las momias más antiguas del mundo, Patrimonio de la Humanidad.'),
                    ],
                },
                {
                    'id': 'carnaval', 'nombre': 'Carnaval', 'icono': 'bi-stars', 'color': 'icono-coral',
                    'texto': 'El Carnaval Andino con la Fuerza del Sol llena las calles de Arica de música y baile.',
                    'datos': [('3 días', 'de fiesta en verano'), ('+65', 'agrupaciones de baile'), ('+100 mil', 'espectadores')],
                    'etiquetas': ['Caporales', 'Morenada', 'Tinku', 'Tobas', 'Diablada'],
                },
            ],
        },
        'gastronomia-clima': {
            'titulo': 'Gastronomía y Clima', 'frase': 'Sabores únicos en la ciudad de la eterna primavera.',
            'foto': 'sitio/img/que_hacer/gastronomia_clima.jpg',
            'temas': [
                {
                    'id': 'gastronomia', 'nombre': 'Gastronomía', 'icono': 'bi-egg-fried', 'color': 'icono-amarillo',
                    'texto': 'Productos de la costa, los valles y el altiplano en una cocina multicultural.',
                    'tarjetas': [
                        ('bi-tree', 'Valles fértiles', 'Aceitunas de Azapa, mangos, guayabas y el vino pintatani.'),
                        ('bi-water', 'Sabores del mar', 'Pescados y mariscos frescos de la costa ariqueña.'),
                        ('bi-fire', 'Sabores del altiplano', 'Carne de llama, quinoa y papas andinas.'),
                    ],
                },
                {
                    'id': 'clima', 'nombre': 'Clima', 'icono': 'bi-brightness-high', 'color': 'icono-azul',
                    'texto': 'Templado en la costa y de grandes contrastes en la altura.',
                    'datos': [('18°C', 'promedio en la costa'), ('Casi 0', 'lluvias en la costa'), ('Ene a mar', 'lluvias en el altiplano')],
                    'tarjetas': [
                        ('bi-sun', 'En la costa', 'Agradable todo el año, ideal para la playa incluso en invierno.'),
                        ('bi-snow2', 'En el interior', 'Días soleados y noches muy frías; en verano llueve en el altiplano.'),
                    ],
                },
            ],
        },
    }
    if pagina not in paginas:
        raise Http404
    return render(request, 'sitio/que_hacer.html', paginas[pagina])
