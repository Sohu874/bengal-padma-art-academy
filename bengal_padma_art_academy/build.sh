
#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

if [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
python manage.py shell -c '
import os
from django.contrib.auth import get_user_model

User = get_user_model()
username = "mrityunjoybhattacharjee"
email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")

if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(
        username=username,
        email=email,
        password=os.environ["DJANGO_SUPERUSER_PASSWORD"]
    )
    print("Principal account created.")
else:
    print("Principal account already exists.")
'
fi
