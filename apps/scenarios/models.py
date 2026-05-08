from django.db import models


class Scenario(models.Model):
    DIFFICULTY_EASY = "easy"
    DIFFICULTY_NORMAL = "normal"
    DIFFICULTY_HARD = "hard"
    DIFFICULTY_EXPERT = "expert"

    DIFFICULTY_CHOICES = [
        (DIFFICULTY_EASY, "Easy"),
        (DIFFICULTY_NORMAL, "Normal"),
        (DIFFICULTY_HARD, "Hard"),
        (DIFFICULTY_EXPERT, "Expert"),
    ]

    title = models.CharField(max_length=100)
    description = models.TextField()
    thumbnail_url = models.URLField(blank=True)
    players = models.CharField(max_length=30)
    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default=DIFFICULTY_NORMAL,
    )
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
