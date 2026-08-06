from sqlalchemy import Column, Integer, String, Text, BigInteger, Boolean, DateTime, UniqueConstraint, Index, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(100), nullable=True)
    first_name = Column(String(200), nullable=False)
    last_name = Column(String(200), nullable=True)
    partner_id = Column(BigInteger, nullable=True, index=True)
    partner_username = Column(String(100), nullable=True)
    is_partner_linked = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())


class Dish(Base):
    __tablename__ = "dishes"
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    image_file_id = Column(String(500), nullable=True)
    cooking_time = Column(Integer, default=30)
    source = Column(String(50), default="wikipedia")
    is_approved = Column(Boolean, default=True)
    created_by = Column(BigInteger, nullable=True, index=True)
    wikipedia_query = Column(String(200), nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class FavoriteDish(Base):
    __tablename__ = "favorites"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    dish_id = Column(Integer, ForeignKey("dishes.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    __table_args__ = (UniqueConstraint("user_id", "dish_id", name="uix_user_dish_favorite"),)


class MealSuggestion(Base):
    __tablename__ = "meal_suggestions"
    id = Column(Integer, primary_key=True)
    from_user_id = Column(BigInteger, nullable=False, index=True)
    to_user_id = Column(BigInteger, nullable=False, index=True)
    dish_id = Column(Integer, ForeignKey("dishes.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(20), default="pending")
    created_at = Column(DateTime, server_default=func.now())
    __table_args__ = (Index("ix_suggestions_to_user_status", "to_user_id", "status"),)


class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=False, index=True)
    username = Column(String(100), nullable=True)
    first_name = Column(String(200), nullable=True)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
