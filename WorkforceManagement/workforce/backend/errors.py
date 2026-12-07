class WorkforceError(Exception):
    """User-facing application rule violation."""


class AuthenticationError(WorkforceError):
    pass


class AuthorizationError(WorkforceError):
    pass


class ValidationError(WorkforceError):
    pass


class NotFoundError(WorkforceError):
    pass
