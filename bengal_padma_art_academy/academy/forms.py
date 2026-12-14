from django import forms
from django.contrib.auth.models import User
from .models import Applicant, FeePayment

class AdmissionForm(forms.ModelForm):
    class Meta:
        model = Applicant
        fields = ["full_name","date_of_birth","guardian_name","phone","email","address","course","experience","photo"]
        widgets = {"date_of_birth": forms.DateInput(attrs={"type":"date"})}

class StudentSignupForm(forms.Form):
    student_id = forms.CharField(max_length=20)
    phone = forms.CharField(max_length=20)
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput, min_length=8)
    def clean(self):
        data = super().clean()
        from .models import Student
        try:
            student = Student.objects.get(student_id=data.get("student_id"), phone=data.get("phone"), active=True)
        except Student.DoesNotExist:
            raise forms.ValidationError("Student ID and phone did not match an active academy record. Contact the principal.")
        if student.user_id:
            raise forms.ValidationError("An account already exists for this student. Contact the principal.")
        if User.objects.filter(username=data.get("username")).exists():
            raise forms.ValidationError("This username is already taken.")
        return data

class PaymentRequestForm(forms.ModelForm):
    class Meta:
        model = FeePayment
        fields = ["amount","period"]
