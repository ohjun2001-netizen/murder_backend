from django.urls import path

from .views import scenario_detail_view, scenario_list_create_view


urlpatterns = [
    path("", scenario_list_create_view, name="scenario_list_create"),
    path("<int:scenario_id>/", scenario_detail_view, name="scenario_detail"),
]
