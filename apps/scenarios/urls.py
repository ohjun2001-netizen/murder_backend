from django.urls import path

from .views import (
    scenario_detail_view,
    scenario_list_create_view,
    scenario_session_create_view,
    scenario_session_crime_scene_view,
    scenario_session_detail_view,
    scenario_session_invite_view,
    scenario_session_join_view,
    scenario_session_message_create_view,
    scenario_session_ready_view,
    scenario_session_start_view,
)


urlpatterns = [
    path("", scenario_list_create_view, name="scenario_list_create"),
    path("<int:scenario_id>/", scenario_detail_view, name="scenario_detail"),
    path("<int:scenario_id>/sessions/", scenario_session_create_view, name="scenario_session_create"),
    path("sessions/<int:session_id>/", scenario_session_detail_view, name="scenario_session_detail"),
    path("sessions/<int:session_id>/invite/", scenario_session_invite_view, name="scenario_session_invite"),
    path("sessions/<int:session_id>/join/", scenario_session_join_view, name="scenario_session_join"),
    path("sessions/<int:session_id>/ready/", scenario_session_ready_view, name="scenario_session_ready"),
    path("sessions/<int:session_id>/messages/", scenario_session_message_create_view, name="scenario_session_message_create"),
    path("sessions/<int:session_id>/start/", scenario_session_start_view, name="scenario_session_start"),
    path("sessions/<int:session_id>/crime-scene/", scenario_session_crime_scene_view, name="scenario_session_crime_scene"),
]
