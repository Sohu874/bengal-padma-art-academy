
#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate

if [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
python manage.py shell <<'PY'
import os
from django.contrib.auth import get_user_model

User = get_user_model()
username = "mrityunjoybhattacharjee"
password = os.environ["DJANGO_SUPERUSER_PASSWORD"]
email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")

user = User.objects.filter(username=username).first()

if user is None:
    user = User.objects.create_superuser(
        username=username,
        email=email,
        password=password
    )
else:
    user.set_password(password)
    user.is_staff = True
    user.is_superuser = True
    user.save()

print("Principal account password updated successfully.")
PY
fi
