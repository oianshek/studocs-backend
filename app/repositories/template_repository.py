from typing import Optional

from app.models import Template
from app.repositories.base import BaseRepository


class TemplateRepository(BaseRepository[Template]):
    model = Template

    async def list_all(self) -> list[Template]:
        return await self._all(self._select().order_by(Template.name))

    async def get_by_name(self, name: str) -> Optional[Template]:
        return await self._one(self._select().where(Template.name == name))
