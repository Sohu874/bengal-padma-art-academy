
from django.contrib import admin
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
    AcademyPaymentSettings,
    BankTransferSubmission,
)


@admin.register(Applicant)
class ApplicantAdmin(admin.ModelAdmin):
    list_display = (
        "application_no",
        "full_name",
        "course",
        "phone",
        "status",
        "submitted_at",
    )
    list_filter = ("status", "course")
    search_fields = ("application_no", "full_name", "phone")


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "student_id",
        "full_name",
        "course",
        "phone",
        "class_start_date",
        "active",
    )
    list_filter = ("course", "active")
    search_fields = ("student_id", "full_name", "phone")
    list_editable = ("class_start_date", "active")
    ordering = ("full_name",)


@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = (
        "receipt_no",
        "student",
        "fee_type",
        "period",
        "amount",
        "status",
        "method",
        "paid_at",
    )
    list_filter = ("fee_type", "status", "method", "period")
    search_fields = (
        "student__full_name",
        "student__student_id",
        "receipt_no",
    )
    readonly_fields = (
        "receipt_no",
        "gateway_order_id",
        "gateway_payment_id",
        "created_at",
        "paid_at",
    )
    ordering = ("-created_at",)


@admin.register(AcademyPaymentSettings)
class AcademyPaymentSettingsAdmin(admin.ModelAdmin):
    list_display = (
        "account_holder_name",
        "bank_name",
        "upi_id",
        "updated_at",
    )

    def has_add_permission(self, request):
        return (
            super().has_add_permission(request)
            and not AcademyPaymentSettings.objects.exists()
        )


@admin.register(BankTransferSubmission)
class BankTransferSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "utr_number",
        "fee_payment",
        "status",
        "submitted_at",
        "reviewed_by",
        "reviewed_at",
    )
    list_filter = ("status", "submitted_at")
    search_fields = (
        "utr_number",
        "fee_payment__student__full_name",
        "fee_payment__student__student_id",
    )
    readonly_fields = (
        "submitted_at",
        "reviewed_at",
        "reviewed_by",
    )
    ordering = ("-submitted_at",)


for model in [
    Notice,
    Event,
    Competition,
    ClassSchedule,
    ExamRoutine,
    GalleryImage,
]:
    admin.site.register(model)


admin.site.site_header = "Bengal Padma Art Academy – Principal Administration"
admin.site.site_title = "Bengal Padma Admin"
admin.site.index_title = "Academy Management"
