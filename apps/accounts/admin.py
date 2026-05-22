from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .models import Profile


User = get_user_model()


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    extra = 0
    fk_name = "user"
    fields = ("birth_year", "gender", "profile_image", "created_at", "updated_at")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "email",
        "birth_year",
        "gender",
        "profile_image",
        "created_at",
    )
    search_fields = ("user__username", "user__email")
    list_filter = ("gender", "created_at")
    readonly_fields = ("created_at", "updated_at")
    fields = ("user", "birth_year", "gender", "profile_image", "created_at", "updated_at")

    @admin.display(ordering="user__email", description="email")
    def email(self, obj):
        return obj.user.email


admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
    list_display = (
        "username",
        "email",
        "get_birth_year",
        "get_gender",
        "get_profile_image",
        "is_staff",
        "is_superuser",
        "date_joined",
    )
    search_fields = ("username", "email", "profile__birth_year")
    list_filter = ("is_staff", "is_superuser", "is_active", "date_joined", "profile__gender")

    @admin.display(ordering="profile__birth_year", description="birth_year")
    def get_birth_year(self, obj):
        return getattr(obj.profile, "birth_year", "")

    @admin.display(ordering="profile__gender", description="gender")
    def get_gender(self, obj):
        return getattr(obj.profile, "gender", "")

    @admin.display(description="profile_image")
    def get_profile_image(self, obj):
        profile = getattr(obj, "profile", None)
        if not profile or not profile.profile_image:
            return ""
        return profile.profile_image.name
