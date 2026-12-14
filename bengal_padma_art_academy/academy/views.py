
import json
import hmac
import hashlib
from decimal import Decimal, InvalidOperation
from io import BytesIO
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.models import User
from django.db import transaction
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from reportlab.pdfgen import canvas

from .models import (
    Applicant,
    Student,
    Notice,
    Event,
    Competition,
    ClassSchedule,
    ExamRoutine,
    GalleryImage,
    FeePayment,
)

from .forms import (
    AdmissionForm,
    StudentSignupForm,
    PaymentRequestForm,
)


# --------------------------------------------------
# PUBLIC WEBSITE
# --------------------------------------------------

def home(request):
    return render(request, "academy/home.html", {
        "notices": Notice.objects.filter(is_published=True)[:4],
        "events": Event.objects.filter(is_past=False)[:3],
        "competitions": Competition.objects.filter(is_published=True)[:3],
        "gallery": GalleryImage.objects.all()[:6],
    })


def admission(request):
    form = AdmissionForm(request.POST or None, request.FILES or None)

    if request.method == "POST" and form.is_valid():
        applicant = form.save()
        request.session["application_no"] = applicant.application_no
        return redirect("admission_success")

    return render(request, "academy/admission.html", {"form": form})


def admission_success(request):
    return render(request, "academy/admission_success.html", {
        "application_no": request.session.get("application_no")
    })


def notices(request):
    return render(request, "academy/list.html", {
        "heading": "Notice Board",
        "items": Notice.objects.filter(is_published=True),
        "kind": "notice",
    })


def events(request):
    return render(request, "academy/list.html", {
        "heading": "Academy Events",
        "items": Event.objects.all(),
        "kind": "event",
    })


def competitions(request):
    return render(request, "academy/list.html", {
        "heading": "Competitions",
        "items": Competition.objects.filter(is_published=True),
        "kind": "competition",
    })


def schedule(request):
    return render(request, "academy/schedule.html", {
        "items": ClassSchedule.objects.all()
    })


def exams(request):
    return render(request, "academy/exams.html", {
        "items": ExamRoutine.objects.all()
    })


def gallery(request):
    return render(request, "academy/gallery.html", {
        "items": GalleryImage.objects.all()
    })


# --------------------------------------------------
# STUDENT ACCOUNT
# --------------------------------------------------

def student_signup(request):
    form = StudentSignupForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data

        student = Student.objects.get(
            student_id=data["student_id"],
            phone=data["phone"],
            active=True,
        )

        user = User.objects.create_user(
            username=data["username"],
            password=data["password"],
        )

        student.user = user
        student.save()

        login(request, user)
        return redirect("student_dashboard")

    return render(request, "academy/form_page.html", {
        "form": form,
        "heading": "Create Student Account",
    })


def student_login(request):
    error = None

    if request.method == "POST":
        user = authenticate(
            request,
            username=request.POST.get("username"),
            password=request.POST.get("password"),
        )

        if user and hasattr(user, "academy_profile"):
            login(request, user)
            return redirect("student_dashboard")

        error = "Login details are incorrect or this account is not a student account."

    return render(request, "academy/login.html", {"error": error})


def student_logout(request):
    logout(request)
    return redirect("home")


def student_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if (
            not request.user.is_authenticated
            or not hasattr(request.user, "academy_profile")
        ):
            return redirect("login")

        return view(request, *args, **kwargs)

    return wrapped


# --------------------------------------------------
# STUDENT DASHBOARD AND MONTHLY FEES
# --------------------------------------------------

@student_required
def student_dashboard(request):
    student = request.user.academy_profile
    today = timezone.localdate()

    # Create this month's ₹200 fee only after classes start.
    if (
        student.active
        and student.class_start_date
        and today >= student.class_start_date
    ):
        current_period = today.strftime("%B %Y")

        FeePayment.objects.get_or_create(
            student=student,
            fee_type="Monthly",
            period=current_period,
            defaults={
                "amount": Decimal("200.00"),
                "status": "Pending",
            },
        )

    payments = student.payments.all().order_by("-created_at")

    return render(request, "academy/student_dashboard.html", {
        "student": student,
        "payments": payments,
    })


# Retained for compatibility with the existing website.
@student_required
def create_fee(request):
    student = request.user.academy_profile
    form = PaymentRequestForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        fee = form.save(commit=False)
        fee.student = student
        fee.save()
        return redirect("student_dashboard")

    return render(request, "academy/form_page.html", {
        "form": form,
        "heading": "Add Fee Due",
    })


# --------------------------------------------------
# ONLINE PAYMENT
# --------------------------------------------------

@student_required
def pay_fee(request, pk):
    fee = get_object_or_404(
        FeePayment,
        pk=pk,
        student=request.user.academy_profile,
        status="Pending",
    )

    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        messages.error(
            request,
            "Online payments are not configured yet. "
            "Please contact the principal or pay offline.",
        )
        return redirect("student_dashboard")

    try:
        import razorpay

        client = razorpay.Client(
            auth=(
                settings.RAZORPAY_KEY_ID,
                settings.RAZORPAY_KEY_SECRET,
            )
        )

        order = client.order.create({
            "amount": int(fee.amount * 100),
            "currency": "INR",
            "receipt": f"fee-{fee.pk}",
        })

        fee.gateway_order_id = order["id"]
        fee.save(update_fields=["gateway_order_id"])

        return render(request, "academy/checkout.html", {
            "fee": fee,
            "order": order,
            "key_id": settings.RAZORPAY_KEY_ID,
        })

    except Exception:
        messages.error(
            request,
            "Unable to start online payment. Please try again or contact the principal.",
        )
        return redirect("student_dashboard")


@csrf_exempt
def verify_payment(request):
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")

    try:
        data = json.loads(request.body)

        order_id = data["razorpay_order_id"]
        payment_id = data["razorpay_payment_id"]
        signature = data["razorpay_signature"]

        message = f"{order_id}|{payment_id}".encode()

        expected = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode(),
            message,
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected, signature):
            return HttpResponseBadRequest("Invalid payment signature")

        with transaction.atomic():
            fee = FeePayment.objects.select_for_update().get(
                gateway_order_id=order_id,
                status="Pending",
            )

            fee.gateway_payment_id = payment_id
            fee.method = "Razorpay"
            fee.status = "Paid"
            fee.save()

        return HttpResponse(
            json.dumps({
                "ok": True,
                "receipt_url": f"/fees/{fee.pk}/receipt/",
            }),
            content_type="application/json",
        )

    except Exception:
        return HttpResponseBadRequest("Payment verification failed")


# --------------------------------------------------
# PDF RECEIPT
# --------------------------------------------------

@student_required
def receipt(request, pk):
    fee = get_object_or_404(
        FeePayment,
        pk=pk,
        student=request.user.academy_profile,
        status="Paid",
    )

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)

    pdf.setTitle("Bengal Padma Art Academy Fee Receipt")

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(55, 790, "BENGAL PADMA ART ACADEMY")

    pdf.setFont("Helvetica", 10)
    pdf.drawString(
        55,
        770,
        "Mahadebpur, Near Bridge, Nagarukhra, Haringhata, Nadia, WB - 741257",
    )

    pdf.line(55, 755, 540, 755)

    rows = [
        ("Receipt No.", fee.receipt_no),
        ("Student", fee.student.full_name),
        ("Student ID", fee.student.student_id),
        ("Course", fee.student.course),
        ("Fee Type", fee.fee_type),
        ("Fee Period", fee.period),
        ("Amount", f"INR {fee.amount}"),
        ("Payment Method", fee.method),
        (
            "Payment Date",
            str(fee.paid_at.date() if fee.paid_at else ""),
        ),
        ("Transaction ID", fee.gateway_payment_id or "Offline"),
    ]

    y = 720

    for label, value in rows:
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(65, y, label)

        pdf.setFont("Helvetica", 11)
        pdf.drawString(210, y, str(value)[:65])

        y -= 32

    pdf.line(55, y, 540, y)

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(65, y - 35, "PAID - Thank you.")

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(65, y - 60, "This is a computer-generated receipt.")

    pdf.showPage()
    pdf.save()

    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/pdf",
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{fee.receipt_no}.pdf"'
    )

    return response


# --------------------------------------------------
# PRINCIPAL ACCESS
# --------------------------------------------------

def principal_required(view):
    return user_passes_test(
        lambda user: user.is_authenticated and user.is_staff
    )(view)


@principal_required
def principal_dashboard(request):
    return render(request, "academy/principal_dashboard.html", {
        "applicants": Applicant.objects.all().order_by("-submitted_at")[:12],
        "students": Student.objects.all().order_by("full_name"),
        "payments": FeePayment.objects.all().order_by("-created_at")[:15],
        "paid_total": FeePayment.objects.filter(status="Paid").count(),
        "pending_total": FeePayment.objects.filter(status="Pending").count(),
    })


# --------------------------------------------------
# PRINCIPAL: GENERATE MONTHLY FEES
# --------------------------------------------------

@principal_required
def generate_monthly_fees(request):
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")

    today = timezone.localdate()
    current_period = today.strftime("%B %Y")

    eligible_students = Student.objects.filter(
        active=True,
        class_start_date__isnull=False,
        class_start_date__lte=today,
    )

    created_count = 0

    for student in eligible_students:
        fee, created = FeePayment.objects.get_or_create(
            student=student,
            fee_type="Monthly",
            period=current_period,
            defaults={
                "amount": Decimal("200.00"),
                "status": "Pending",
            },
        )

        if created:
            created_count += 1

    messages.success(
        request,
        f"{created_count} monthly fee record(s) generated for {current_period}.",
    )

    return redirect("principal_dashboard")


# --------------------------------------------------
# PRINCIPAL: APPROVE OR REJECT ADMISSION
# --------------------------------------------------

@principal_required
def decide_applicant(request, pk, decision):
    if request.method != "POST" or decision not in ["approve", "reject"]:
        return HttpResponseBadRequest("Invalid action")

    applicant = get_object_or_404(Applicant, pk=pk)

    if decision == "reject":
        applicant.status = "Rejected"
        applicant.save()

    else:
        with transaction.atomic():
            applicant.status = "Approved"
            applicant.save()

            student_id = "BPA-" + applicant.application_no[-6:]

            Student.objects.create(
                student_id=student_id,
                full_name=applicant.full_name,
                phone=applicant.phone,
                course=applicant.course,
            )

            messages.success(
                request,
                f"Application approved. Student ID: {student_id}. "
                "The student can now create an account using this ID "
                "and registered phone number.",
            )

    return redirect("principal_dashboard")


# --------------------------------------------------
# PRINCIPAL: RECORD OFFLINE PAYMENT
# --------------------------------------------------

@principal_required
def offline_payment(request):
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")

    student = get_object_or_404(
        Student,
        pk=request.POST.get("student"),
    )

    try:
        amount = Decimal(request.POST.get("amount", "0"))
    except (InvalidOperation, TypeError):
        messages.error(request, "Enter a valid amount.")
        return redirect("principal_dashboard")

    if amount <= 0:
        messages.error(request, "Enter a valid amount.")
        return redirect("principal_dashboard")

    fee_type = request.POST.get("fee_type", "Monthly")

    if fee_type not in ["Admission", "Monthly"]:
        messages.error(request, "Invalid fee type.")
        return redirect("principal_dashboard")

    method = request.POST.get("method", "Cash")

    if method not in ["Cash", "Bank Transfer", "UPI", "Other"]:
        messages.error(request, "Invalid payment method.")
        return redirect("principal_dashboard")

    period = request.POST.get("period", "").strip()

    if not period:
        period = (
            "Admission Fee"
            if fee_type == "Admission"
            else timezone.localdate().strftime("%B %Y")
        )

    fee = FeePayment.objects.create(
        student=student,
        fee_type=fee_type,
        amount=amount,
        period=period,
        status="Paid",
        method=method,
    )

    messages.success(
        request,
        f"Offline payment recorded successfully. Receipt: {fee.receipt_no}",
    )

    return redirect("principal_dashboard")
