from django.db import models


class ContactMessage(models.Model):

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        READ = "READ", "Read"
        REPLIED = "REPLIED", "Replied"
        CLOSED = "CLOSED", "Closed"

    name = models.CharField(max_length=150)

    email = models.EmailField()

    subject = models.CharField(max_length=200)

    message = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        db_table = "livora_contact_messages"

    def __str__(self):
        return f"{self.subject} - {self.email}"