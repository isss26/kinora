from django.utils.translation import gettext_lazy as _

WARNINGS = {
    'verified': _('Модель построена по проверенным планам и фото.'),
    'reconstructed': _('Модель восстановлена по фото и описаниям, размеры приблизительные.'),
    'illustrative': _('Иллюстративная модель: планировка условная, не соответствует реальному зданию.'),
}
AVAILABILITY_NOTE = _('Доступность уточняется на сайте кинотеатра')


def default_scene(cinema):
    floors = list(cinema.floors.all()) or []
    floors_count = len(floors) or cinema.floors_count or 1
    halls = list(cinema.halls.all())
    halls_count = len(halls) or cinema.halls_count or 1
    per_floor = -(-halls_count // floors_count)
    return {
        'building': {'width': 40, 'depth': 30, 'floor_height': 4.5, 'floors': floors_count},
        'floors': [
            {
                'number': floor.number if floors else n + 1,
                'rooms': [{'kind': 'lobby', 'x': 0, 'z': 0, 'width': 14, 'depth': 10}] + [
                    {'kind': 'hall', 'index': n * per_floor + i, 'x': -12 + i * 12, 'z': 10, 'width': 10, 'depth': 12}
                    for i in range(min(per_floor, halls_count - n * per_floor))
                ],
                'stairs': [{'x': 16, 'z': -10}] if floors_count > 1 else [],
            }
            for n, floor in enumerate(floors or [None] * floors_count)
        ],
        'doors': [{'x': 0, 'z': -15, 'kind': 'entrance'}],
    }


def scene_payload(cinema):
    tour = getattr(cinema, 'tour', None)
    accuracy = tour.accuracy if tour else 'illustrative'
    return {
        'cinema': {'name': cinema.name, 'slug': cinema.slug, 'address': cinema.address,
                   'floors_count': cinema.floors_count, 'halls_count': cinema.halls_count},
        'accuracy': accuracy,
        'warning': str(WARNINGS[accuracy]),
        'model_url': tour.model_url if tour else '',
        'floors': [{'id': f.id, 'number': f.number, 'name': f.name} for f in cinema.floors.all()],
        'points': [
            {'name': p.name, 'kind': p.kind, 'x': p.x, 'y': p.y, 'z': p.z, 'floor': p.floor_id, 'hall': p.hall_id}
            for p in (tour.points.all() if tour else [])
        ],
        'halls': [hall_payload(hall) for hall in cinema.halls.select_related('floor').prefetch_related('seats')],
        'scene': (tour.scene if tour and tour.scene else default_scene(cinema)),
    }


def hall_payload(hall):
    seats = [{'row': s.row, 'number': s.number, 'category': s.category, 'price': float(s.price) if s.price is not None else None}
             for s in hall.seats.all()]
    return {
        'id': hall.id, 'name': hall.name, 'floor': hall.floor.number if hall.floor else None,
        'rows': hall.rows, 'seats_per_row': hall.seats_per_row, 'capacity': hall.capacity,
        'formats': hall.formats, 'is_vip': hall.is_vip, 'layout_verified': hall.layout_verified,
        'layout': hall.layout, 'seats': seats, 'availability_note': str(AVAILABILITY_NOTE),
    }
