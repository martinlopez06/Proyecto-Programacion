COLOR_PREDETERMINADO = '#FFFFFF'

# Si 'solo_premium' es True, solo los usuarios Premium pueden elegir los colores de ese grupo.
GRUPOS_COLORES = [
    {
        'nombre': 'Amarillos claros',
        'emoji': '🟡',
        'solo_premium': False,
        'colores': [
            ('Amarillo claro', '#FFFFE0'),
            ('Amarillo pastel', '#FFFACD'),
            ('Amarillo maíz claro', '#FFF8DC'),
            ('Amarillo marfil', '#FFFFF0'),
            ('Amarillo pálido', '#FAFAD2'),
            ('Beige amarillento', '#F5F5DC'),
        ],
    },
    {
        'nombre': 'Naranjas claros',
        'emoji': '🟠',
        'solo_premium': True,
        'colores': [
            ('Naranja pastel', '#FFE5B4'),
            ('Durazno', '#FFDAB9'),
            ('Papaya claro', '#FFEFD5'),
            ('Naranja suave', '#FAD6A5'),
            ('Naranja crema', '#FCE5CD'),
            ('Bisque', '#FFE4C4'),
        ],
    },
    {
        'nombre': 'Rojos claros',
        'emoji': '🔴',
        'solo_premium': True,
        'colores': [
            ('Rosa claro', '#FFC0CB'),
            ('Rojo pastel', '#FFCCCB'),
            ('Rosa niebla', '#FFE4E1'),
            ('Rosa lavanda', '#FFF0F5'),
            ('Rosa empolvado', '#FADADD'),
            ('Rosa bebé', '#F4C2C2'),
        ],
    },
    {
        'nombre': 'Violetas y lilas claros',
        'emoji': '🟣',
        'solo_premium': True,
        'colores': [
            ('Lavanda', '#E6E6FA'),
            ('Lila', '#DDA0DD'),
            ('Violeta pastel', '#E6CCFF'),
            ('Malva claro', '#F3E5F5'),
            ('Orquídea clara', '#EADCF8'),
            ('Violeta pálido', '#F5E6FF'),
        ],
    },
    {
        'nombre': 'Azules claros',
        'emoji': '🔵',
        'solo_premium': False,
        'colores': [
            ('Azul claro', '#ADD8E6'),
            ('Azul hielo', '#B0E0E6'),
            ('Cian claro', '#E0FFFF'),
            ('Celeste', '#87CEFA'),
            ('Azul pastel', '#D6F0FF'),
            ('Azul Alice', '#F0F8FF'),
            ('Azul nube', '#DDEBF7'),
            ('Azul bebé', '#C9E4F6'),
        ],
    },
    {
        'nombre': 'Verdes claros',
        'emoji': '🟢',
        'solo_premium': False,
        'colores': [
            ('Verde claro', '#90EE90'),
            ('Verde pastel', '#98FB98'),
            ('Verde amarillento', '#ADFF2F'),
            ('Verde salvia', '#C1E1C1'),
            ('Verde menta', '#D0F0C0'),
            ('Verde agua', '#E0F2E9'),
            ('Verde mielada (Honeydew)', '#F0FFF0'),
            ('Verde primavera suave', '#CCFFCC'),
        ],
    },
    {
        'nombre': 'Marrones claros, beige y tierra',
        'emoji': '🟤',
        'solo_premium': True,
        'colores': [
            ('Marrón claro', '#D2B48C'),
            ('Trigo', '#F5DEB3'),
            ('Beige arena', '#E8DCC4'),
            ('Crema', '#F3E5AB'),
            ('Almendra', '#FAEBD7'),
            ('Capuchino claro', '#EED9C4'),
            ('Arena clara', '#EAD8B1'),
        ],
    },
    {
        'nombre': 'Blancos, grises claros y neutros',
        'emoji': '⚪',
        'solo_premium': False,
        'colores': [
            ('Blanco', '#FFFFFF'),
            ('Gris claro', '#F5F5F5'),
            ('Gris suave', '#DCDCDC'),
            ('Blanco hueso', '#FAF9F6'),
            ('Blanco fantasma', '#F8F8FF'),
            ('Gris perla', '#F0F0F0'),
            ('Gris ceniza', '#EDEDED'),
        ],
    },
    {
        'nombre': 'Rosados claros',
        'emoji': '🩷',
        'solo_premium': True,
        'colores': [
            ('Rosa pastel', '#FFB6C1'),
            ('Rosa bebé claro', '#F8C8DC'),
            ('Rosa algodón', '#FFD1DC'),
            ('Rosa pétalo', '#FCE4EC'),
            ('Rosa blush', '#FDE2E4'),
        ],
    },
    {
        'nombre': 'Turquesas y aguamarinas claros',
        'emoji': '🩵',
        'solo_premium': True,
        'colores': [
            ('Turquesa claro', '#AFEEEE'),
            ('Turquesa pastel', '#B2DFDB'),
            ('Aguamarina', '#7FFFD4'),
            ('Cian pastel', '#CCFFFF'),
            ('Verde azulado claro', '#D1F2EB'),
        ],
    },
    {
        'nombre': 'Otros colores cálidos claros',
        'emoji': '🟤',
        'solo_premium': True,
        'colores': [
            ('Camel claro', '#E6C9A8'),
            ('Rosa beige', '#F4E1D2'),
            ('Terracota pastel', '#E8CFC4'),
            ('Salmón claro', '#F2D2BD'),
            ('Vainilla', '#F7E7CE'),
            ('Miel clara', '#FFE4B5'),
        ],
    },
]


def colores_permitidos(es_premium):
    """Conjunto de códigos de color que puede usar el usuario según su plan."""
    return {
        codigo
        for grupo in GRUPOS_COLORES
        if es_premium or not grupo['solo_premium']
        for _, codigo in grupo['colores']
    }


def grupos_para(es_premium):
    """Grupos para mostrar en pantalla, marcando cuáles están bloqueados."""
    return [
        {**grupo, 'bloqueado': grupo['solo_premium'] and not es_premium}
        for grupo in GRUPOS_COLORES
    ]