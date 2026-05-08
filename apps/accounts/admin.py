from django.contrib import admin

from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "birth_year", "gender", "created_at")
    search_fields = ("user__username", "user__email")
    list_filter = ("gender", "created_at")
