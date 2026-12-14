
from decimal import Decimal
import uuid

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from django.contrib.auth.models import User


ADMISSION_FEE = Decimal("500.00")
MONTHLY_FEE = Decimal("200.00")


class Applicant(models.Model):
    COURSE_CHOICES = [
        ("Painting", "Painting"),
        ("Sculpture", "Sculpture"),
    ]

    STATUS = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    application_no = models.CharField(max_length=20, unique=True, blank=True)
    full_name = models.CharField(max_length=140)
    date_of_birth = models.DateField()
    guardian_name = models.CharField(max_length=140)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField()
    course = models.CharField(max_length=20, choices=COURSE_CHOICES)
    experience = models.TextField(blank=True)
    photo = models.ImageField(upload_to="applicants/", blank=True, null=True)
    status = models.CharField(max_length=12, choices=STATUS, default="Pending")
    submitted_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.application_no:
            self.application_no = "BPA-" + uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.application_no} - {self.full_name}"


class Student(models.Model):
    COURSE_CHOICES = [
        ("Painting", "Painting"),
        ("Sculpture", "Sculpture"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="academy_profile",
    )
    student_id = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=140)
    phone = models.CharField(max_length=20)
    course = models.CharField(max_length=20, choices=COURSE_CHOICES)
    admission_date = models.DateField(default=timezone.localdate)

    class_start_date = models.DateField(
        null=True,
        blank=True,
        help_text="Monthly fees start from this date's month.",
    )

    active = models.BooleanField(default=True)

    def create_monthly_fee(self, year, month):
        if not self.class_start_date or not self.active:
            return None

        fee_month = timezone.datetime(year, month, 1).date()
        start_month = self.class_start_date.replace(day=1)

        if fee_month < start_month:
            return None

        period = fee_month.strftime("%B %Y")

        payment, created = FeePayment.objects.get_or_create(
            student=self,
            fee_type="Monthly",
            period=period,
            defaults={
                "amount": MONTHLY_FEE,
                "status": "Pending",
            },
        )
        return payment

    def __str__(self):
        return f"{self.student_id} - {self.full_name}"


class Notice(models.Model):
    title = models.CharField(max_length=180)
    body = models.TextField()
    publish_date = models.DateField(default=timezone.localdate)
    event_date = models.DateField(blank=True, null=True)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-publish_date", "-id"]

    def __str__(self):
        return self.title


class Event(models.Model):
    title = models.CharField(max_length=180)
    description = models.TextField()
    event_date = models.DateField()
    is_past = models.BooleanField(default=False)
    image = models.ImageField(upload_to="events/", blank=True, null=True)

    class Meta:
        ordering = ["-event_date"]

    def __str__(self):
        return self.title


class Competition(models.Model):
    title = models.CharField(max_length=180)
    category = models.CharField(
        max_length=30,
        choices=[
            ("Painting", "Painting"),
            ("Sculpture", "Sculpture"),
            ("Both", "Both"),
        ],
    )
    details = models.TextField()
    deadline = models.DateField(blank=True, null=True)
    result = models.TextField(blank=True)
    is_published = models.BooleanField(default=True)

    def __str__(self):
        return self.title


class ClassSchedule(models.Model):
    course = models.CharField(
        max_length=20,
        choices=[
            ("Painting", "Painting"),
            ("Sculpture", "Sculpture"),
        ],
    )
    day = models.CharField(
        max_length=12,
        choices=[
            (d, d) for d in [
                "Monday", "Tuesday", "Wednesday", "Thursday",
                "Friday", "Saturday", "Sunday",
            ]
        ],
    )
    start_time = models.TimeField()
    end_time = models.TimeField()
    details = models.CharField(max_length=180, blank=True)

    class Meta:
        ordering = ["day", "start_time"]

    def __str__(self):
        return f"{self.course} {self.day}"


class ExamRoutine(models.Model):
    title = models.CharField(max_length=180)
    course = models.CharField(
        max_length=20,
        choices=[
            ("Painting", "Painting"),
            ("Sculpture", "Sculpture"),
            ("Both", "Both"),
        ],
    )
    exam_date = models.DateField()
    start_time = models.TimeField()
    details = models.CharField(max_length=180, blank=True)

    class Meta:
        ordering = ["exam_date", "start_time"]

    def __str__(self):
        return self.title


class GalleryImage(models.Model):
    title = models.CharField(max_length=140)
    image = models.ImageField(upload_to="gallery/")
    description = models.CharField(max_length=250, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class FeePayment(models.Model):
    FEE_TYPES = [
        ("Admission", "Admission Fee"),
        ("Monthly", "Monthly Fee"),
    ]

    STATUS = [
        ("Pending", "Pending"),
        ("Paid", "Paid"),
        ("Failed", "Failed"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    fee_type = models.CharField(
        max_length=15,
        choices=FEE_TYPES,
        default="Monthly",
    )
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    period = models.CharField(
        max_length=80,
        help_text="Admission Fee or a month, e.g. January 2027",
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS,
        default="Pending",
    )
    method = models.CharField(max_length=30, default="Offline")
    gateway_order_id = models.CharField(max_length=100, blank=True)
    gateway_payment_id = models.CharField(max_length=100, blank=True)
    receipt_no = models.CharField(max_length=30, unique=True, blank=True)
    paid_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.status == "Paid":
            if not self.receipt_no:
                self.receipt_no = "BPA-R-" + uuid.uuid4().hex[:9].upper()
            if not self.paid_at:
                self.paid_at = timezone.now()

        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.student.full_name} - "
            f"{self.get_fee_type_display()} - "
            f"{self.period} - {self.status}"
        )


class AcademyPaymentSettings(models.Model):
    account_holder_name = models.CharField(max_length=150, blank=True)
    bank_name = models.CharField(max_length=150, blank=True)
    account_number = models.CharField(max_length=40, blank=True)
    ifsc_code = models.CharField(max_length=20, blank=True)
    branch_name = models.CharField(max_length=150, blank=True)
    upi_id = models.CharField(max_length=100, blank=True)
    qr_code = models.ImageField(
        upload_to="payment_qr/",
        blank=True,
        null=True,
    )
    payment_instructions = models.TextField(
        blank=True,
        default="Please submit your UTR/reference number after making payment.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Academy Payment Settings"
        verbose_name_plural = "Academy Payment Settings"

    def __str__(self):
        return "Academy Payment Settings"


class BankTransferSubmission(models.Model):
    STATUS = [
        ("Pending", "Pending Verification"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    fee_payment = models.ForeignKey(
        FeePayment,
        on_delete=models.CASCADE,
        related_name="bank_submissions",
    )
    utr_number = models.CharField(max_length=100, unique=True)
    screenshot = models.ImageField(
        upload_to="bank_submissions/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
    )
    status = models.CharField(
        max_length=12,
        choices=STATUS,
        default="Pending",
    )
    student_note = models.TextField(blank=True)
    principal_note = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_bank_submissions",
    )
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.utr_number} - {self.status}"


@receiver(post_save, sender=Student)
def create_student_admission_fee(sender, instance, created, **kwargs):
    if created:
        FeePayment.objects.get_or_create(
            student=instance,
            fee_type="Admission",
            period="Admission Fee",
            defaults={
                "amount": ADMISSION_FEE,
                "status": "Pending",
            },
        )
