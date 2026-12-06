from django.db import IntegrityError
from rest_framework.exceptions import ValidationError

from core.exceptions import api_exception_handler


def test_integrity_error_becomes_409_without_leaking_details():
    error = IntegrityError(
        "duplicate key... DETAIL: Failing row contains (secret data)"
    )

    response = api_exception_handler(error, {})

    assert response.status_code == 409
    assert "secret data" not in str(response.data)


def test_drf_errors_are_handled_as_usual():
    response = api_exception_handler(ValidationError({"title": ["bad"]}), {})

    assert response.status_code == 400


def test_other_errors_are_left_unhandled():
    assert api_exception_handler(ValueError("boom"), {}) is None
