from abc import ABC, abstractmethod
from typing import TypeVar, Generic, List, Optional, Type, Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func

T = TypeVar('T')

class BaseRepository(Generic[T], ABC):
    """Base repository with common CRUD operations"""
    
    def __init__(self, session: AsyncSession, model_class: Type[T]):
        self.session = session
        self.model_class = model_class
    
    async def get_by_id(self, id: UUID) -> Optional[T]:
        """Get entity by ID"""
        result = await self.session.execute(
            select(self.model_class).where(self.model_class.id == id)
        )
        return result.scalars().first()
    
    async def get_all(self) -> List[T]:
        """Get all entities"""
        result = await self.session.execute(select(self.model_class))
        return list(result.scalars().all())
    
    async def create(self, entity: T) -> T:
        """Create new entity"""
        self.session.add(entity)
        await self.session.flush()
        return entity
    
    async def update(self, entity: T) -> T:
        """Update entity"""
        await self.session.merge(entity)
        await self.session.flush()
        return entity
    
    async def delete(self, entity: T) -> None:
        """Delete entity"""
        await self.session.delete(entity)
        await self.session.flush()
    
    async def count(self, **filter_by) -> int:
        """Count entities with filter"""
        query = select(func.count()).select_from(self.model_class)
        
        for key, value in filter_by.items():
            if hasattr(self.model_class, key):
                query = query.where(getattr(self.model_class, key) == value)
                
        result = await self.session.execute(query)
        return result.scalar() or 0