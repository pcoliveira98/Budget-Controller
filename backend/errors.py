class DomainError(Exception):
    pass


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class InvalidInputError(DomainError):
    pass


class UnauthorizedError(DomainError):
    pass


class TooManyRequestsError(DomainError):
    pass


class InvalidReferenceError(DomainError):
    pass


class ForbiddenError(DomainError):
    pass
