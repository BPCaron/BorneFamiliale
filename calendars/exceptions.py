class MissingGoogleScopesError(Exception):
    def __init__(self, missing_scopes: set[str]):
        self.missing_scopes = missing_scopes

        super().__init__("Certaines autorisations Google sont manquantes.")


class InvalidGoogleTokenError(Exception):
    pass


class InvalidGoogleCodeError(Exception):
    """Code d'autorisation expiré, déjà utilisé ou refusé par Google."""


class GoogleAuthorizationRevokedError(Exception):
    """Accès révoqué ou refresh token expiré : il faut reconnecter le compte."""


class GoogleServiceUnavailableError(Exception):
    pass


class CalendarAccountAlreadyLinkedError(Exception):
    pass


class CalendarAccountEmailConflictError(Exception):
    pass
