class TechStoreError(Exception):
    """Базова помилка додатку."""


class NotFoundError(TechStoreError):
    """Сутність не знайдено в базі даних."""


class ValidationError(TechStoreError):
    """Некоректні вхідні дані."""


class InsufficientStockError(TechStoreError):
    """Недостатньо товару на складі."""


class InvalidStateError(TechStoreError):
    """Операція заборонена для поточного стану сутності."""


class ConflictError(TechStoreError):
    """Конфлікт даних або одночасного оновлення (race condition / unique)."""