from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.crypto import get_random_string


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
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="created_scenarios",
        null=True,
        blank=True,
    )
    rooms_data = models.JSONField(default=list, blank=True)
    characters_data = models.JSONField(default=list, blank=True)
    truths_data = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class ScenarioPlayRecord(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="scenario_play_records",
    )
    scenario = models.ForeignKey(
        Scenario,
        on_delete=models.CASCADE,
        related_name="play_records",
    )
    participants = models.JSONField(default=list, blank=True)
    summary = models.TextField(blank=True)
    my_rating = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)],
    )
    played_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-played_at", "-created_at"]

    def __str__(self):
        return f"{self.user.username} - {self.scenario.title}"


class ScenarioSession(models.Model):
    STATUS_SCHEDULED = "scheduled"
    STATUS_LOBBY = "lobby"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_COMPLETED = "completed"

    STATUS_CHOICES = [
        (STATUS_SCHEDULED, "Scheduled"),
        (STATUS_LOBBY, "Lobby"),
        (STATUS_IN_PROGRESS, "In Progress"),
        (STATUS_COMPLETED, "Completed"),
    ]

    scenario = models.ForeignKey(
        Scenario,
        on_delete=models.CASCADE,
        related_name="sessions",
    )
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="hosted_scenario_sessions",
    )
    host_nickname = models.CharField(max_length=50)
    invite_code = models.CharField(max_length=8, unique=True, editable=False)
    scheduled_for = models.DateTimeField()
    max_players = models.PositiveSmallIntegerField(default=6)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_SCHEDULED,
    )
    current_phase = models.CharField(max_length=50, blank=True)
    phase_index = models.PositiveSmallIntegerField(default=0)
    phase_time_left = models.PositiveSmallIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.invite_code:
            self.invite_code = self._generate_invite_code()
        super().save(*args, **kwargs)

    def _generate_invite_code(self):
        while True:
            code = get_random_string(8).upper()
            if not ScenarioSession.objects.filter(invite_code=code).exists():
                return code

    def __str__(self):
        return f"{self.scenario.title} ({self.invite_code})"


class ScenarioSessionParticipant(models.Model):
    STATUS_INVITED = "invited"
    STATUS_JOINED = "joined"
    STATUS_READY = "ready"

    STATUS_CHOICES = [
        (STATUS_INVITED, "Invited"),
        (STATUS_JOINED, "Joined"),
        (STATUS_READY, "Ready"),
    ]

    session = models.ForeignKey(
        ScenarioSession,
        on_delete=models.CASCADE,
        related_name="participants",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="scenario_session_participations",
        null=True,
        blank=True,
    )
    nickname = models.CharField(max_length=50)
    is_host = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_INVITED,
    )
    joined_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "nickname"],
                name="unique_session_nickname",
            ),
        ]

    def __str__(self):
        return f"{self.session.invite_code} - {self.nickname}"


class ScenarioSessionMessage(models.Model):
    session = models.ForeignKey(
        ScenarioSession,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="scenario_session_messages",
        null=True,
        blank=True,
    )
    sender_name = models.CharField(max_length=50)
    text = models.TextField()
    is_system = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.session.invite_code} - {self.sender_name}"
