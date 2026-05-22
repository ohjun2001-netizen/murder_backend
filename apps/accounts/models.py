from django.conf import settings
from django.db import models


class Profile(models.Model):
    GENDER_MALE = "M"
    GENDER_FEMALE = "F"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    birth_year = models.PositiveSmallIntegerField(null=True, blank=True)
    gender = models.CharField(blank=True)
    profile_image = models.FileField(upload_to="profile_images/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} profile"
