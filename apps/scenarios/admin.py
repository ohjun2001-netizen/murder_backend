from django.contrib import admin

from .models import (
    Scenario,
    ScenarioPlayRecord,
    ScenarioSession,
    ScenarioSessionMessage,
    ScenarioSessionParticipant,
)


@admin.register(Scenario)
class ScenarioAdmin(admin.ModelAdmin):
    list_display = ("title", "players", "difficulty", "rating", "created_at")
    search_fields = ("title", "description")
    list_filter = ("difficulty", "created_at")


@admin.register(ScenarioPlayRecord)
class ScenarioPlayRecordAdmin(admin.ModelAdmin):
    list_display = ("user", "scenario", "my_rating", "played_at")
    search_fields = ("user__username", "scenario__title", "summary")
    list_filter = ("played_at",)


class ScenarioSessionParticipantInline(admin.TabularInline):
    model = ScenarioSessionParticipant
    extra = 0


class ScenarioSessionMessageInline(admin.TabularInline):
    model = ScenarioSessionMessage
    extra = 0


@admin.register(ScenarioSession)
class ScenarioSessionAdmin(admin.ModelAdmin):
    list_display = ("scenario", "host_nickname", "invite_code", "status", "scheduled_for", "started_at")
    search_fields = ("scenario__title", "host__username", "host_nickname", "invite_code")
    list_filter = ("status", "scheduled_for", "started_at")
    inlines = (ScenarioSessionParticipantInline, ScenarioSessionMessageInline)


@admin.register(ScenarioSessionParticipant)
class ScenarioSessionParticipantAdmin(admin.ModelAdmin):
    list_display = ("nickname", "session", "status", "is_host", "joined_at")
    search_fields = ("nickname", "session__invite_code", "session__scenario__title")
    list_filter = ("status", "is_host", "joined_at")


@admin.register(ScenarioSessionMessage)
class ScenarioSessionMessageAdmin(admin.ModelAdmin):
    list_display = ("session", "sender_name", "is_system", "created_at")
    search_fields = ("session__invite_code", "sender_name", "text")
    list_filter = ("is_system", "created_at")
