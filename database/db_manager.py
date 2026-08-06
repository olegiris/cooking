from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, update, delete, func
from config import DATABASE_URL
from database.models import Base, User, Dish, FavoriteDish, MealSuggestion, Report

engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


class DatabaseManager:
    @staticmethod
    async def get_user(user_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(User).where(User.user_id == user_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def create_user(user_id: int, first_name: str, username: str = None, last_name: str = None):
        async with AsyncSessionLocal() as session:
            try:
                user = User(user_id=user_id, username=username, first_name=first_name, last_name=last_name)
                session.add(user)
                await session.commit()
                return user
            except Exception:
                await session.rollback()
                return await DatabaseManager.get_user(user_id)

    @staticmethod
    async def update_partner(user_id: int, partner_id: int, partner_username: str = None):
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(User).where(User.user_id == user_id)
                .values(partner_id=partner_id, partner_username=partner_username, is_partner_linked=True)
            )
            await session.commit()

    @staticmethod
    async def unlink_partner(user_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(User).where(User.user_id == user_id)
                .values(partner_id=None, partner_username=None, is_partner_linked=False)
            )
            await session.commit()

    @staticmethod
    async def get_all_dishes():
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Dish).where(Dish.is_approved == True))
            return result.scalars().all()

    @staticmethod
    async def get_dish_by_id(dish_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Dish).where(Dish.id == dish_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def create_dish(name: str, description: str, image_url: str, cooking_time: int,
                          created_by: int = None, source: str = "wikipedia", wikipedia_query: str = None):
        async with AsyncSessionLocal() as session:
            dish = Dish(name=name, description=description, image_url=image_url,
                        cooking_time=cooking_time, created_by=created_by, source=source, wikipedia_query=wikipedia_query)
            session.add(dish)
            await session.commit()
            await session.refresh(dish)
            return dish

    @staticmethod
    async def update_dish_image_file_id(dish_id: int, file_id: str):
        async with AsyncSessionLocal() as session:
            await session.execute(update(Dish).where(Dish.id == dish_id).values(image_file_id=file_id))
            await session.commit()

    @staticmethod
    async def delete_dish(dish_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(delete(Dish).where(Dish.id == dish_id))
            await session.commit()

    @staticmethod
    async def get_user_dishes(user_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Dish).where(Dish.created_by == user_id))
            return result.scalars().all()

    @staticmethod
    async def get_favorite_dishes(user_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Dish).join(FavoriteDish, Dish.id == FavoriteDish.dish_id)
                .where(FavoriteDish.user_id == user_id, Dish.is_approved == True)
            )
            return result.scalars().all()

    @staticmethod
    async def add_favorite(user_id: int, dish_id: int):
        async with AsyncSessionLocal() as session:
            existing = await session.execute(
                select(FavoriteDish).where(FavoriteDish.user_id == user_id, FavoriteDish.dish_id == dish_id)
            )
            if existing.scalar_one_or_none():
                return
            fav = FavoriteDish(user_id=user_id, dish_id=dish_id)
            session.add(fav)
            await session.commit()

    @staticmethod
    async def remove_favorite(user_id: int, dish_id: int):
        async with AsyncSessionLocal() as session:
            await session.execute(
                delete(FavoriteDish).where(FavoriteDish.user_id == user_id, FavoriteDish.dish_id == dish_id)
            )
            await session.commit()

    @staticmethod
    async def create_suggestion(from_user_id: int, to_user_id: int, dish_id: int):
        async with AsyncSessionLocal() as session:
            suggestion = MealSuggestion(from_user_id=from_user_id, to_user_id=to_user_id, dish_id=dish_id)
            session.add(suggestion)
            await session.commit()
            await session.refresh(suggestion)
            return suggestion

    @staticmethod
    async def get_pending_suggestions(user_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(MealSuggestion).where(
                    MealSuggestion.to_user_id == user_id, MealSuggestion.status == "pending"
                ).order_by(MealSuggestion.created_at.desc())
            )
            return result.scalars().all()

    @staticmethod
    async def update_suggestion_status(suggestion_id: int, status: str):
        async with AsyncSessionLocal() as session:
            await session.execute(update(MealSuggestion).where(MealSuggestion.id == suggestion_id).values(status=status))
            await session.commit()

    @staticmethod
    async def get_suggestion_by_id(suggestion_id: int):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(MealSuggestion).where(MealSuggestion.id == suggestion_id))
            return result.scalar_one_or_none()

    @staticmethod
    async def get_all_users(limit: int = 100, offset: int = 0):
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(User).limit(limit).offset(offset))
            return result.scalars().all()

    @staticmethod
    async def get_user_count():
        async with AsyncSessionLocal() as session:
            return (await session.execute(select(func.count()).select_from(User))).scalar()

    @staticmethod
    async def get_dish_count():
        async with AsyncSessionLocal() as session:
            return (await session.execute(select(func.count()).select_from(Dish))).scalar()

    @staticmethod
    async def get_suggestion_count():
        async with AsyncSessionLocal() as session:
            return (await session.execute(select(func.count()).select_from(MealSuggestion))).scalar()

    @staticmethod
    async def create_report(user_id: int, username: str, first_name: str, text: str):
        async with AsyncSessionLocal() as session:
            report = Report(user_id=user_id, username=username, first_name=first_name, text=text)
            session.add(report)
            await session.commit()
            await session.refresh(report)
            return report
