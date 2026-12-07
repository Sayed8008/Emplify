"""Employee's Workforce Management System."""

from .backend.database import Database
from .backend.services import WorkforceService

__all__ = ["Database", "WorkforceService"]

