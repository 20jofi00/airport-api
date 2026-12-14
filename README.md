# Airport API

A REST API for managing airports, flights and ticket bookings.

Built with Python, Django REST Framework, PostgreSQL and Docker.

## Features

- User registration with email and password.
- JWT authentication.
- Viewing and updating the current user's profile.
- Airport, airplane, crew and route management.
- Flight search by departure airport, arrival airport and departure date.
- Flight details with occupied seats.
- Available seat counts in flight lists.
- Creating orders with multiple tickets.
- Viewing and cancelling your own orders.
- Pagination.

Staff users can manage airport data. Regular authenticated users can
view airport data and manage their own orders.

Flights cannot be deleted through the API.

