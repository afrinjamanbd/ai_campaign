```bash
#!/bin/bash

# Exit on error
set -e

source venv/bin/activate

# Run migrations
echo "Applying database migrations..."
python manage.py migrate --noinput

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput

# Run ASGI server with Daphne
echo "Starting Daphne ASGI server..."
daphne -b 0.0.0.0 -p 8000 campaign_api.asgi:application

```
