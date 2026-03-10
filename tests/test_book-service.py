import sys
from pathlib import Path
from datetime import datetime

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend" / "book-service"))

import pytest_asyncio
from models import BookModel


@pytest_asyncio.fixture(scope="function")
async def create_book_fixture(db_session):
    """Fixture to create a test book"""
    book = BookModel(
        title="Test Book",
        author="Test Author",
        published_date=datetime(2022, 1, 1)
    )
    db_session.add(book)
    db_session.commit()
    db_session.refresh(book)
    return book


def test_create_book_success(db_session):
    """Test creating a book successfully"""
    book = BookModel(
        title="Test Book",
        author="Test Author",
        published_date=datetime(2022, 1, 1)
    )
    db_session.add(book)
    db_session.commit()
    db_session.refresh(book)
    
    assert book.id is not None
    assert book.title == "Test Book"
    assert book.author == "Test Author"
    assert book.published_date == datetime(2022, 1, 1)


def test_get_book_success(db_session, create_book_fixture):
    """Test retrieving a book successfully"""
    book = db_session.query(BookModel).filter(
        BookModel.id == create_book_fixture.id
    ).first()
    
    assert book is not None
    assert book.title == "Test Book"
    assert book.author == "Test Author"
    assert book.published_date == datetime(2022, 1, 1)


def test_book_not_found(db_session):
    """Test retrieving a non-existent book"""
    book = db_session.query(BookModel).filter(BookModel.id == 9999).first()
    assert book is None


def test_update_book(db_session, create_book_fixture):
    """Test updating a book"""
    create_book_fixture.title = "Updated Book"
    db_session.commit()
    
    updated_book = db_session.query(BookModel).filter(
        BookModel.id == create_book_fixture.id
    ).first()
    
    assert updated_book.title == "Updated Book"


def test_delete_book(db_session, create_book_fixture):
    """Test deleting a book"""
    book_id = create_book_fixture.id
    db_session.delete(create_book_fixture)
    db_session.commit()
    
    deleted_book = db_session.query(BookModel).filter(
        BookModel.id == book_id
    ).first()
    
    assert deleted_book is None
