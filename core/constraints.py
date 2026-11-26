from django.db import models
from django.utils.translation import gettext_lazy as _

DEFAULT_NOT_BLANK_MESSAGE = _("This field cannot be blank.")


def not_blank(field, message=DEFAULT_NOT_BLANK_MESSAGE):
    return models.CheckConstraint(
        condition=~models.Q(**{f"{field}__regex": r"^\s*$"}),
        name=f"%(app_label)s_%(class)s_{field}_not_blank",
        violation_error_message=message,
    )
