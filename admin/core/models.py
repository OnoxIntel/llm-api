from __future__ import annotations

from django.db import models
from django.utils import timezone


class Dataset(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        managed = False
        db_table = "datasets"
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"{self.name} (#{self.id})"


class Prompt(models.Model):
    id = models.BigAutoField(primary_key=True)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, db_column="dataset_id", related_name="prompts")
    text = models.TextField()
    category = models.CharField(max_length=100, blank=True, default="")
    expected = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "prompts"
        ordering = ["id"]

    def __str__(self) -> str:
        return f"Prompt #{self.id} ({self.dataset_id})"


class EvaluationRun(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    id = models.BigAutoField(primary_key=True)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, db_column="dataset_id", related_name="runs")
    models = models.JSONField(default=list)
    metrics = models.JSONField(default=list)
    status = models.CharField(max_length=20, choices=Status.choices)
    created_at = models.DateTimeField()
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    error = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "evaluation_runs"
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"Run #{self.id} ({self.status})"


class EvaluationResult(models.Model):
    id = models.BigAutoField(primary_key=True)
    run = models.ForeignKey(EvaluationRun, on_delete=models.CASCADE, db_column="run_id", related_name="results")
    prompt = models.ForeignKey(Prompt, on_delete=models.CASCADE, db_column="prompt_id", related_name="results")
    model = models.CharField(max_length=100)
    output = models.TextField(blank=True, default="")
    expected = models.TextField(blank=True, null=True)
    input_tokens = models.IntegerField(default=0)
    output_tokens = models.IntegerField(default=0)
    latency_ms = models.FloatField(default=0.0)
    cost_usd = models.FloatField(default=0.0)
    is_exact_match = models.BooleanField(null=True, blank=True)
    error = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "evaluation_results"
        ordering = ["-id"]

    def __str__(self) -> str:
        return f"Result #{self.id} ({self.model})"
