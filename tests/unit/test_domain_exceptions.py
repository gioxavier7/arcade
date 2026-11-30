import pytest

from app.domain.exceptions.domain_exceptions import (
    ArcadiaError,
    AuthenticationError,
    DuplicateError,
    NotFoundError,
    PermissionError as DomainPermissionError,
    ValidationError,
)


@pytest.mark.parametrize(
    "exception_type",
    [
        ArcadiaError,
        ValidationError,
        NotFoundError,
        DuplicateError,
        DomainPermissionError,
        AuthenticationError,
    ],
)
def test_domain_exceptions_can_be_caught_as_arcadia_error(
    exception_type: type[ArcadiaError],
) -> None:
    with pytest.raises(ArcadiaError, match="domain failure") as error:
        raise exception_type("domain failure")

    assert isinstance(error.value, exception_type)

