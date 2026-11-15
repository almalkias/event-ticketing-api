import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _


class Organization(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    name = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(name__regex=r"^\s*$"),
                name="organization_name_not_blank",
                violation_error_message=_("Organization name cannot be blank."),
            )
        ]

    def __str__(self):
        return self.name
