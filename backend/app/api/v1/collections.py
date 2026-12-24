from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import get_current_user
from app.core.errors import AppError
from app.database.session import get_db_session
from app.models import Collection, User
from app.schemas.documents import CollectionCreate, CollectionResponse, CollectionUpdate

router = APIRouter(prefix="/collections", tags=["collections"])


@router.post("", response_model=CollectionResponse, status_code=status.HTTP_201_CREATED)
async def create_collection(payload: CollectionCreate, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> Collection:
    existing = await session.scalar(select(Collection).where(Collection.user_id == user.id, Collection.name == payload.name.strip()))
    if existing:
        raise AppError(409, "duplicate_collection", "A collection with this name already exists.")
    collection = Collection(user_id=user.id, name=payload.name.strip(), description=payload.description)
    session.add(collection)
    await session.commit()
    await session.refresh(collection)
    return collection


@router.get("", response_model=list[CollectionResponse])
async def list_collections(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> list[Collection]:
    result = await session.scalars(select(Collection).where(Collection.user_id == user.id).order_by(Collection.created_at.desc()))
    return list(result)


@router.patch("/{collection_id}", response_model=CollectionResponse)
async def update_collection(collection_id: str, payload: CollectionUpdate, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> Collection:
    collection = await session.scalar(select(Collection).where(Collection.id == collection_id, Collection.user_id == user.id))
    if not collection:
        raise AppError(404, "collection_not_found", "The collection was not found.")
    if payload.name is not None:
        collection.name = payload.name.strip()
    collection.description = payload.description
    await session.commit()
    await session.refresh(collection)
    return collection


@router.delete("/{collection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_collection(collection_id: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db_session)) -> None:
    collection = await session.scalar(select(Collection).where(Collection.id == collection_id, Collection.user_id == user.id))
    if not collection:
        raise AppError(404, "collection_not_found", "The collection was not found.")
    await session.delete(collection)
    await session.commit()

