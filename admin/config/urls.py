from django.contrib import admin
from django.http import HttpRequest, HttpResponse
from django.urls import path


def home(_request: HttpRequest) -> HttpResponse:
    return HttpResponse("LLM Eval Admin is running. Go to /admin/.")


urlpatterns = [
    path("", home),
    path("admin/", admin.site.urls),
]
