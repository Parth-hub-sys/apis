from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from user_item_db import Item, User, UserItem, get_session


class UserCreate(BaseModel):
    Name: str = Field(min_length=1, max_length=50)
    username: str = Field(min_length=1, max_length=50)
    email: str = Field(max_length=255)


class UserUpdate(BaseModel):
    Name: str | None = Field(default=None, min_length=1, max_length=50)
    username: str | None = Field(default=None, min_length=1, max_length=50)
    email: str | None = Field(default=None, max_length=255)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    Name: str
    username: str
    email: str


class ItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    Color: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=500)


class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    Color: str | None = Field(default=None, max_length=50)
    description: str | None = Field(default=None, max_length=500)


class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    Color: str | None
    description: str | None


class UserItemCreate(BaseModel):
    user_id: int
    item_id: int
    quantity: int = Field(default=1, ge=1)


class UserItemUpdate(BaseModel):
    quantity: int = Field(ge=1)


class UserItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    item_id: int
    quantity: int


async def get_or_404(session: AsyncSession, model: type[User] | type[Item] | type[UserItem], object_id: int):
    result = await session.get(model, object_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"{model.__name__} not found")
    return result


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


app = FastAPI(title="User Item API", version="0.2.0", lifespan=lifespan)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.post("/users", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def create_user(payload: UserCreate, session: AsyncSession = Depends(get_session)):
    user = User(**payload.model_dump())
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Username or email already exists")
    await session.refresh(user)
    return user


@app.get("/users", response_model=list[UserRead])
async def list_users(session: AsyncSession = Depends(get_session)):
    return (await session.scalars(select(User).order_by(User.id))).all()


@app.get("/users/{user_id}", response_model=UserRead)
async def get_user(user_id: int, session: AsyncSession = Depends(get_session)):
    return await get_or_404(session, User, user_id)


@app.patch("/users/{user_id}", response_model=UserRead)
async def update_user(user_id: int, payload: UserUpdate, session: AsyncSession = Depends(get_session)):
    user = await get_or_404(session, User, user_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Username or email already exists")
    await session.refresh(user)
    return user


@app.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, session: AsyncSession = Depends(get_session)):
    await session.delete(await get_or_404(session, User, user_id))
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/items", response_model=ItemRead, status_code=status.HTTP_201_CREATED)
async def create_item(payload: ItemCreate, session: AsyncSession = Depends(get_session)):
    item = Item(**payload.model_dump())
    session.add(item)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Item name already exists")
    await session.refresh(item)
    return item


@app.get("/items", response_model=list[ItemRead])
async def list_items(session: AsyncSession = Depends(get_session)):
    return (await session.scalars(select(Item).order_by(Item.id))).all()


@app.get("/items/{item_id}", response_model=ItemRead)
async def get_item(item_id: int, session: AsyncSession = Depends(get_session)):
    return await get_or_404(session, Item, item_id)


@app.patch("/items/{item_id}", response_model=ItemRead)
async def update_item(item_id: int, payload: ItemUpdate, session: AsyncSession = Depends(get_session)):
    item = await get_or_404(session, Item, item_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Item name already exists")
    await session.refresh(item)
    return item


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id: int, session: AsyncSession = Depends(get_session)):
    await session.delete(await get_or_404(session, Item, item_id))
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/user-items", response_model=UserItemRead, status_code=status.HTTP_201_CREATED)
async def create_user_item(
    user_id: int,
    item_id: int,
    quantity: int = 1,
    session: AsyncSession = Depends(get_session),
):
    await get_or_404(session, User, user_id)
    await get_or_404(session, Item, item_id)

    link = UserItem(
        user_id=user_id,
        item_id=item_id,
        quantity=quantity,
    )
    session.add(link)

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status_code=409,
            detail="This user already has this item",
        )

    await session.refresh(link)
    return link


@app.get("/user-items", response_model=list[UserItemRead])
async def list_user_items(session: AsyncSession = Depends(get_session)):
    return (await session.scalars(select(UserItem).order_by(UserItem.id))).all()


@app.patch("/user-items/{link_id}", response_model=UserItemRead)
async def update_user_item(link_id: int, payload: UserItemUpdate, session: AsyncSession = Depends(get_session)):
    link = await get_or_404(session, UserItem, link_id)
    link.quantity = payload.quantity
    await session.commit()
    await session.refresh(link)
    return link


@app.delete("/user-items/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_item(link_id: int, session: AsyncSession = Depends(get_session)):
    await session.delete(await get_or_404(session, UserItem, link_id))
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@app.get("/user/{user_id}/items", response_model=list[ItemRead])
async def list_user_items(user_id: int, session: AsyncSession = Depends(get_session)):
    await get_or_404(session, User, user_id)
    return (await session.scalars(select(Item).join(UserItem).where(UserItem.user_id == user_id))).all()

@app.get("/item/{item_id}/users", response_model=list[UserRead])
async def list_item_users(item_id: int, session: AsyncSession = Depends(get_session)):
    await get_or_404(session, Item, item_id)
    return (await session.scalars(select(User).join(UserItem).where(UserItem.item_id == item_id))).all()


if __name__ == "__main__":
    main()
