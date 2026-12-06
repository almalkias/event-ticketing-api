import logging

from django.db import IntegrityError
from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None and isinstance(exc, IntegrityError):
        logger.warning("IntegrityError in %s: %s", context.get("view"), exc)
        return Response(
            {"detail": _("This request conflicts with existing data.")},
            status=status.HTTP_409_CONFLICT,
        )

    return response
