
# SMOKE & PITA

A full-stack restaurant management and online ordering application built with Django and Django REST Framework.

## Project Status

Currently in active development as a personal software engineering portfolio project.

## Features

### Customer Website
- Dynamic restaurant menu
- Product categories and special offers
- Shopping cart and checkout
- Customer registration and authentication
- Online table reservations
- Order confirmation emails
- English and Greek language support

### Restaurant Management Dashboard
- Product creation and editing
- Product availability management
- Order management
- Table and reservation management
- Reservation analytics and statistics
- Role-based access control

### Internationalization
- Django internationalization (i18n)
- Database-driven product translations
- Local LibreTranslate API integration
- Automatic translation generation
- Manual translation editing
- Custom translation management commands

## Technologies

- Python
- Django
- Django REST Framework
- SQLite
- HTML5
- CSS3
- JavaScript
- LibreTranslate
- Git and GitHub

## Installation

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the dependencies:

```powershell
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and configure your environment variables.

Apply database migrations:

```powershell
python manage.py migrate
```

Create a Django administrator:

```powershell
python manage.py createsuperuser
```

Start the development server:

```powershell
python manage.py runserver
```

Open http://127.0.0.1:8000.

## Translation Management

Automatic translation generation requires a separate local LibreTranslate instance.

The application provides custom management commands:

```powershell
python manage.py translate_products
python manage.py sync_translations
python manage.py apply_template_translations
```

GNU gettext is required to extract and compile Django translation catalogs.

## Testing

Run the automated dashboard and product tests:

```powershell
python manage.py test dashboard products
```

The project includes tests for product translations, form validation, database integration and Django Admin functionality.

## Security

Sensitive credentials are managed through environment variables. Local databases, virtual environments and uploaded media files are excluded from version control.

## Future Improvements

- Further internationalization improvements
- Additional automated tests
- Enhanced coupon and discount functionality
- Production deployment
- User interface and performance improvements

## Disclaimer

This is a demonstration application developed for educational and portfolio purposes. It does not process real commercial transactions.
