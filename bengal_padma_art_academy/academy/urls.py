
from django.urls import path
from . import views


urlpatterns = [
    path("", views.home, name="home"),

    # Public website
    path("admission/", views.admission, name="admission"),
    path("admission/success/", views.admission_success, name="admission_success"),
    path("notices/", views.notices, name="notices"),
    path("events/", views.events, name="events"),
    path("competitions/", views.competitions, name="competitions"),
    path("schedule/", views.schedule, name="schedule"),
    path("exams/", views.exams, name="exams"),
    path("gallery/", views.gallery, name="gallery"),

    # Student account
    path("signup/", views.student_signup, name="student_signup"),
    path("login/", views.student_login, name="login"),
    path("logout/", views.student_logout, name="logout"),
    path("student/", views.student_dashboard, name="student_dashboard"),

    # Fee payments
    path("fees/create/", views.create_fee, name="create_fee"),
    path("fees/<int:pk>/pay/", views.pay_fee, name="pay_fee"),
    path("fees/verify/", views.verify_payment, name="verify_payment"),
    path("fees/<int:pk>/receipt/", views.receipt, name="receipt"),

    # Student bank transfer submission
    path(
        "fees/<int:pk>/bank-transfer/",
        views.submit_bank_transfer,
        name="submit_bank_transfer",
    ),

    # Principal dashboard
    path("principal/", views.principal_dashboard, name="principal_dashboard"),

    path(
        "principal/payment-settings/",
        views.principal_payment_settings,
        name="principal_payment_settings",
    ),

    path(
        "principal/applicant/<int:pk>/<str:decision>/",
        views.decide_applicant,
        name="decide_applicant",
    ),

    path(
        "principal/offline-payment/",
        views.offline_payment,
        name="offline_payment",
    ),

    path(
        "principal/generate-monthly-fees/",
        views.generate_monthly_fees,
        name="generate_monthly_fees",
    ),

    # Principal bank transfer verification
    path(
        "principal/bank-transfer/<int:pk>/<str:decision>/",
        views.review_bank_transfer,
        name="review_bank_transfer",
    ),
]
