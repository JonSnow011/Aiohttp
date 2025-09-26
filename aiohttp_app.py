from aiohttp import web
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, Integer, String, Text, DateTime, select
from datetime import datetime
import pydantic
from typing import Union
import json

# Настройка базы данных
DATABASE_URL = "sqlite+aiosqlite:///./advertisements.db"

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


# Модель базы данных (адаптированная из models.py)
class Advertisement(Base):
    __tablename__ = "advertisements"

    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    date = Column(DateTime, default=datetime.utcnow)
    owner = Column(String(50), nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'date': self.date.isoformat(),
            'owner': self.owner
        }


# Валидация (адаптированная из server.py)
class CreateAdModel(pydantic.BaseModel):
    title: str
    description: str
    owner: str

    @pydantic.validator("title")
    def min_max_length(cls, value: str):
        if 1 > len(value) > 50:
            raise ValueError('Title should be from 1 to 50 characters')
        return value


# Обработка ошибок
class HTTPError(Exception):
    def __init__(self, status_code: int, message: Union[str, list, dict]):
        self.status_code = status_code
        self.message = message


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def validate(unvalidated_data: dict, validation_model):
    try:
        return validation_model(**unvalidated_data).dict()
    except pydantic.ValidationError as er:
        raise HTTPError(400, er.errors())


@web.middleware
async def error_middleware(request, handler):
    try:
        response = await handler(request)
        return response
    except HTTPError as e:
        return web.json_response({'message': e.message}, status=e.status_code)
    except Exception as e:
        return web.json_response({'message': f'Internal server error: {str(e)}'}, status=500)


# Роуты API
async def create_advertisement(request):
    data = await request.json()

    if not data or not data.get('title') or not data.get('description') or not data.get('owner'):
        raise HTTPError(400, 'All fields are required')

    # Валидация
    validated_data = validate(data, CreateAdModel)

    async with AsyncSessionLocal() as session:
        advertisement = Advertisement(
            title=validated_data['title'],
            description=validated_data['description'],
            owner=validated_data['owner']
        )

        session.add(advertisement)
        await session.commit()
        await session.refresh(advertisement)

        return web.json_response(advertisement.to_dict(), status=201)


async def get_advertisement(request):
    ad_id = int(request.match_info['ad_id'])

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Advertisement).where(Advertisement.id == ad_id))
        advertisement = result.scalar_one_or_none()

        if not advertisement:
            raise HTTPError(404, 'Advertisement not found')

        return web.json_response(advertisement.to_dict())


async def update_advertisement(request):
    ad_id = int(request.match_info['ad_id'])
    data = await request.json()

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Advertisement).where(Advertisement.id == ad_id))
        advertisement = result.scalar_one_or_none()

        if not advertisement:
            raise HTTPError(404, 'Advertisement not found')

        if not data:
            raise HTTPError(400, 'No data provided')

        # Валидация частичного обновления
        if 'title' in data or 'description' in data or 'owner' in data:
            temp_data = {
                'title': data.get('title', advertisement.title),
                'description': data.get('description', advertisement.description),
                'owner': data.get('owner', advertisement.owner)
            }
            validated_data = validate(temp_data, CreateAdModel)
        else:
            raise HTTPError(400, 'No valid fields to update')

        # Обновление полей
        if 'title' in data:
            advertisement.title = data['title']
        if 'description' in data:
            advertisement.description = data['description']
        if 'owner' in data:
            advertisement.owner = data['owner']

        await session.commit()
        await session.refresh(advertisement)

        return web.json_response({
            'message': 'Advertisement updated successfully',
            'advertisement': advertisement.to_dict()
        })


async def delete_advertisement(request):
    ad_id = int(request.match_info['ad_id'])

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Advertisement).where(Advertisement.id == ad_id))
        advertisement = result.scalar_one_or_none()

        if not advertisement:
            raise HTTPError(404, 'Advertisement not found')

        await session.delete(advertisement)
        await session.commit()

        return web.json_response({'message': 'Advertisement deleted successfully'})


async def get_all_advertisements(request):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Advertisement))
        advertisements = result.scalars().all()

        return web.json_response([ad.to_dict() for ad in advertisements])


async def init_app():
    await init_db()

    app = web.Application(middlewares=[error_middleware])

    # Роуты
    app.router.add_post('/advertisements', create_advertisement)
    app.router.add_get('/advertisements', get_all_advertisements)
    app.router.add_get('/advertisements/{ad_id}', get_advertisement)
    app.router.add_put('/advertisements/{ad_id}', update_advertisement)
    app.router.add_delete('/advertisements/{ad_id}', delete_advertisement)

    return app


if __name__ == '__main__':
    web.run_app(init_app(), host='127.0.0.1', port=5000)