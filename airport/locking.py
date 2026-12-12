from contextlib import contextmanager

from django.db import transaction

from airport.models import Airplane, Flight, Route, Ticket


def _pk(value):
    value = getattr(value, "pk", value)
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _lock_rows(model, ids):
    ids = {value for value in ids if value is not None}
    if not ids:
        return {}
    return {
        obj.pk: obj
        for obj in model.objects.select_for_update()
        .filter(pk__in=ids)
        .order_by("pk")
    }


@contextmanager
def locked_airport_write(model, pk=None, values=None, flight_ids=()):
    values = values if values is not None else {}
    pk = _pk(pk)

    with transaction.atomic():
        tickets = _lock_rows(Ticket, [pk]) if model is Ticket else {}
        ids = {_pk(value) for value in flight_ids}
        ids.update(ticket.flight_id for ticket in tickets.values())
        if model is Flight:
            ids.add(pk)
        if model is Ticket:
            ids.add(_pk(values.get("flight")))
        flights = _lock_rows(Flight, ids)

        route_ids = {flight.route_id for flight in flights.values()}
        airplane_ids = {flight.airplane_id for flight in flights.values()}
        if model is Flight:
            route_ids.add(_pk(values.get("route")))
            airplane_ids.add(_pk(values.get("airplane")))
        elif model is Route:
            route_ids.add(pk)
        elif model is Airplane:
            airplane_ids.add(pk)

        routes = _lock_rows(Route, route_ids)
        airplanes = _lock_rows(Airplane, airplane_ids)

        for flight in flights.values():
            flight.route = routes[flight.route_id]
            flight.airplane = airplanes[flight.airplane_id]
        for ticket in tickets.values():
            ticket.flight = flights[ticket.flight_id]

        objects = {
            Ticket: tickets,
            Flight: flights,
            Route: routes,
            Airplane: airplanes,
        }
        yield {
            "instance": objects[model].get(pk),
            "flights": flights,
            "routes": routes,
            "airplanes": airplanes,
        }
