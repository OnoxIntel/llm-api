from __future__ import annotations

from django.contrib import admin

from .models import Dataset, EvaluationResult, EvaluationRun, Prompt


class PromptInline(admin.TabularInline):
    model = Prompt
    extra = 1
    fields = ("text", "category", "expected")
    show_change_link = True


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "description", "created_at", "prompt_count")
    search_fields = ("name", "description")
    list_filter = ("created_at",)
    readonly_fields = ("created_at",)
    inlines = [PromptInline]

    @admin.display(description="Prompts")
    def prompt_count(self, obj: Dataset) -> int:
        return obj.prompts.count()

    def save_model(self, request, obj, form, change):  # type: ignore[no-untyped-def]
        # created_at is not auto in the unmanaged table; set it on create.
        if not change and not obj.created_at:
            from django.utils import timezone

            obj.created_at = timezone.now()
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):  # type: ignore[no-untyped-def]
        instances = formset.save(commit=False)
        for obj in formset.deleted_objects:
            obj.delete()
        for instance in instances:
            instance.save()
        formset.save_m2m()


@admin.register(Prompt)
class PromptAdmin(admin.ModelAdmin):
    list_display = ("id", "dataset", "category", "short_text", "expected")
    list_filter = ("category", "dataset")
    search_fields = ("text", "expected", "category")

    @admin.display(description="Text")
    def short_text(self, obj: Prompt) -> str:
        return (obj.text[:80] + "…") if len(obj.text) > 80 else obj.text


class EvaluationResultInline(admin.TabularInline):
    model = EvaluationResult
    extra = 0
    can_delete = False
    fields = ("model", "prompt", "latency_ms", "input_tokens", "output_tokens", "cost_usd", "is_exact_match", "error")
    readonly_fields = fields
    show_change_link = True

    def has_add_permission(self, request, obj=None):  # type: ignore[no-untyped-def]
        return False


@admin.register(EvaluationRun)
class EvaluationRunAdmin(admin.ModelAdmin):
    list_display = ("id", "dataset", "status", "models", "created_at", "started_at", "completed_at")
    list_filter = ("status", "created_at", "dataset")
    search_fields = ("id", "dataset__name", "error")
    readonly_fields = (
        "dataset",
        "models",
        "metrics",
        "status",
        "created_at",
        "started_at",
        "completed_at",
        "error",
    )
    inlines = [EvaluationResultInline]

    def has_add_permission(self, request):  # type: ignore[no-untyped-def]
        # Runs are created via the API; keep admin read-oriented.
        return False

    def has_change_permission(self, request, obj=None):  # type: ignore[no-untyped-def]
        # Allow viewing the detail page but all fields are readonly.
        return True

    def has_delete_permission(self, request, obj=None):  # type: ignore[no-untyped-def]
        return False


@admin.register(EvaluationResult)
class EvaluationResultAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "run",
        "prompt",
        "model",
        "latency_ms",
        "input_tokens",
        "output_tokens",
        "cost_usd",
        "is_exact_match",
    )
    list_filter = ("model", "is_exact_match", "run")
    search_fields = ("output", "expected", "model", "error")
    readonly_fields = [f.name for f in EvaluationResult._meta.fields]

    def has_add_permission(self, request):  # type: ignore[no-untyped-def]
        return False

    def has_change_permission(self, request, obj=None):  # type: ignore[no-untyped-def]
        return True

    def has_delete_permission(self, request, obj=None):  # type: ignore[no-untyped-def]
        return False
