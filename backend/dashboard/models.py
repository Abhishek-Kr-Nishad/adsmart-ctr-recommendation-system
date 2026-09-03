import uuid
from django.db import models

class ProcessingLog(models.Model):
    STATUS_CHOICES = [
        ("IN_PROGRESS", "In Progress"),
        ("SUCCESS", "Success"),
        ("FAILED", "Failed"),
    ]
    
    job_id = models.UUIDField(default=uuid.uuid4, unique=True, primary_key=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="IN_PROGRESS")
    processed_chunks = models.IntegerField(default=0)
    total_records = models.IntegerField(default=0)
    error_message = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Job {self.job_id} ({self.status})"
