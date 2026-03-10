from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import BookModel
from kafka_producer import send_book_created_event

router = APIRouter(prefix="/books", tags=["books"])

class BookCreate(BaseModel):
    title: str
    author: str
    published_date: datetime

class Book(BaseModel):
    id: int
    title: str
    author: str
    published_date: datetime
    
    class Config:
        from_attributes = True

@router.get("/", response_model=List[Book])
async def get_books(
    title: Optional[str] = None,
    author: Optional[str] = None,
    published_date: Optional[datetime] = None,
    limit: int = 10,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    query = select(BookModel)
    
    if title:
        query = query.filter(BookModel.title.ilike(f"%{title}%"))
    if author:
        query = query.filter(BookModel.author.ilike(f"%{author}%"))
    if published_date:
        query = query.filter(BookModel.published_date == published_date)
    
    query = query.limit(limit).offset(offset)
    result = await db.execute(query)
    books = result.scalars().all()
    return books

@router.post("/", response_model=Book)
async def create_book(book: BookCreate, db: AsyncSession = Depends(get_db)):
    pub_date = book.published_date
    if pub_date.tzinfo is None:
        from datetime import timezone
        pub_date = pub_date.replace(tzinfo=timezone.utc)
        
    db_book = BookModel(
        title=book.title,
        author=book.author,
        published_date=pub_date
    )
    db.add(db_book)
    await db.commit()
    await db.refresh(db_book)
    import asyncio
    asyncio.create_task(send_book_created_event(db_book.id))
    
    return db_book

@router.get("/{book_id}", response_model=Book)
async def get_book(book_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(BookModel).filter(BookModel.id == book_id))
    book = result.scalar_one_or_none()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book

@router.put("/{book_id}", response_model=Book)
async def update_book(book_id: int, book: BookCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(BookModel).filter(BookModel.id == book_id))
    db_book = result.scalar_one_or_none()
    
    if not db_book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    pub_date = book.published_date
    if pub_date.tzinfo is None:
        from datetime import timezone
        pub_date = pub_date.replace(tzinfo=timezone.utc)
        
    db_book.title = book.title
    db_book.author = book.author
    db_book.published_date = pub_date
    await db.commit()
    await db.refresh(db_book)
    return db_book

@router.delete("/{book_id}")
async def delete_book(book_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(BookModel).filter(BookModel.id == book_id))
    db_book = result.scalar_one_or_none()
    
    if not db_book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    await db.delete(db_book)
    await db.commit()
    return {"message": "Book deleted successfully"}
