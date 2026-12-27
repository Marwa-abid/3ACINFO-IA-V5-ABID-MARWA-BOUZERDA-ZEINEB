class BusinessError(Exception):
    """Erreur métier renvoyée telle quelle à l'API et à l'agent."""

    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def not_found(what: str) -> BusinessError:
    return BusinessError("introuvable", f"{what} introuvable.", 404)
