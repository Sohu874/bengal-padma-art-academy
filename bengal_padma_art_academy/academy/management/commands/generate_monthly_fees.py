
from django.core.management.base import BaseCommand
from django.utils import timezone

from academy.models import Student


class Command(BaseCommand):
    help = "Generate monthly fees for eligible active students."

    def handle(self, *args, **options):
        today = timezone.localdate()

        created_count = 0
        skipped_count = 0

        students = Student.objects.filter(active=True)

        for student in students.iterator():
            result = student.create_monthly_fee(
                today.year,
                today.month,
            )

            if result is None:
                skipped_count += 1
                continue

            payment, created = result

            if created:
                created_count += 1
            else:
                skipped_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"{created_count} monthly fee record(s) generated "
                f"for {today.strftime('%B %Y')}."
            )
        )

        self.stdout.write(
            f"{skipped_count} student(s) skipped or already billed."
        )

