from django.contrib import admin

from .models import Scenario


@admin.register(Scenario)
class ScenarioAdmin(admin.ModelAdmin):
    list_display = ("title", "players", "difficulty", "rating", "created_at")
    search_fields = ("title", "description")
    list_filter = ("difficulty", "created_at")
