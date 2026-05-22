from django.urls import path

from .views import health, main_page_data


urlpatterns = [
    path("health/", health, name="health"),
    path("main/", main_page_data, name="main_page_data"),
]
