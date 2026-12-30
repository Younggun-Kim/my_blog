class EmailAlreadyExistsError(Exception):
    pass


class TooManyLoginAttemptsError(Exception):
    pass


class InvalidRefreshTokenError(Exception):
    pass
