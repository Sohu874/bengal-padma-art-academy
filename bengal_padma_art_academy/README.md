# Bengal Padma Art Academy

A Django website starter for academy information, admissions, student accounts, notices, events, schedules, exams, fee records, receipts and principal administration.

## 1. Run locally (Windows PowerShell)

Install Python 3.12 or newer, then open this folder in VS Code.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/

- Public website: `/`
- Django principal/admin content manager: `/admin/`
- Principal dashboard: `/principal/`
- Student signup: `/signup/`
- Student login: `/login/`

## 2. First setup

1. Sign in to `/admin/` using the superuser.
2. Add class schedules, exam routines, notices, events, competitions and gallery photos.
3. Add a Student record for every admitted student. Set a unique Student ID and their phone number.
4. Students can create an account at `/signup/` using the Student ID and phone number supplied by the academy.
5. Review applications in `/principal/`. Approving an application creates a student record without a login. Give the student their Student ID; they can then create their own login at `/signup/` using that ID and their registered phone number.

## 3. Fees

The principal can record cash, bank transfer, cheque or other offline payments from `/principal/`. A paid record gets a receipt number. Students can download their PDF receipt from their dashboard.

To enable online card/netbanking/UPI payments, create a Razorpay account and configure its test keys first. Put `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` in the environment. The checkout uses Razorpay Checkout; payment status is changed to Paid only after server-side signature verification. Test in Razorpay test mode before going live. Enable the payment methods supported by your Razorpay account.

For production, configure Razorpay webhooks as an additional reconciliation mechanism, use HTTPS, rotate secrets, and have the principal reconcile payments daily. Do not store card data on this site.

## 4. Deploy on Render

1. Push this project to a new GitHub repository.
2. Create a Render Web Service from that repository.
3. Build command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
4. Start command: `gunicorn config.wsgi:application`
5. Add environment variables: `SECRET_KEY` (strong random secret), `DEBUG=False`, `ALLOWED_HOSTS=your-service.onrender.com`, `CSRF_TRUSTED_ORIGINS=https://your-service.onrender.com`, and `DATABASE_URL` from a managed PostgreSQL database.
6. Add Razorpay live keys only after testing and business verification.
7. Configure persistent media storage (object storage) before accepting uploaded images; ephemeral web-service disks may lose uploads on redeploy.

## Important production checklist

- Set a unique long `SECRET_KEY`; never commit `.env`.
- Use PostgreSQL and persistent media storage.
- Set `DEBUG=False`, HTTPS, allowed hosts and trusted origins correctly.
- Create a separate principal staff account; do not share the superuser login.
- Set up backups, privacy notice, consent and data-retention process.
- Add verified contact email, logo, actual class timetable, fees and school photos.
- Review admission approval and student credential provisioning before public launch.
- Online payments are disabled until Razorpay credentials are configured.
