from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("resume_history", "0001_initial"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name="InterviewSession", fields=[
        ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
        ("role", models.CharField(max_length=120)),
        ("level", models.CharField(max_length=30)),
        ("topics", models.JSONField(default=list)),
        ("questions", models.JSONField(default=list)),
        ("answers", models.JSONField(default=list)),
        ("created_at", models.DateTimeField(auto_now_add=True)),
        ("completed_at", models.DateTimeField(null=True, blank=True)),
        ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
    ], options={"ordering": ["-created_at", "-id"]})]
