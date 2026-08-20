import pytest
import os
import tempfile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.db.database import Base, get_db
from app.db import models
from app.core.config import settings
from app.main import app

# Create a test database
fd, temp_db_path = tempfile.mkstemp(suffix=".db")
print(f"CREATED TEST DB: {temp_db_path}")
os.close(fd)
TEST_DATABASE_URL = f"sqlite:///{temp_db_path}"

engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

import app.db.database
app.db.database.SessionLocal = TestingSessionLocal
app.db.database.engine = engine

@pytest.fixture(autouse=True, scope="session")
def setup_test_db():
    print(f"\n--- SETUP TEST DB: {TEST_DATABASE_URL} ---")
    # Setup test DB
    Base.metadata.create_all(bind=engine)
    
    # Use a temp upload dir
    temp_upload_dir = tempfile.mkdtemp()
    orig_upload_dir = settings.UPLOAD_DIR
    settings.UPLOAD_DIR = temp_upload_dir
    
    yield
    
    # Teardown
    Base.metadata.drop_all(bind=engine)
    os.remove(temp_db_path)
    
    # clean upload dir
    import shutil
    shutil.rmtree(temp_upload_dir, ignore_errors=True)
    settings.UPLOAD_DIR = orig_upload_dir

@pytest.fixture(autouse=True)
def clear_caches():
    from app.services.dataset_store import dataset_store
    dataset_store._cache.clear()
    
    from src.core.cache import tool_cache
    tool_cache.clear()

@pytest.fixture(autouse=True)
def reset_settings():
    # Save original settings
    orig_api = settings.API_KEY
    orig_rows = settings.MAX_DATASET_ROWS
    orig_cols = settings.MAX_DATASET_COLUMNS
    orig_size = settings.MAX_UPLOAD_SIZE_MB
    orig_prompt = settings.MAX_PROMPT_LENGTH
    orig_env = settings.ENVIRONMENT
    orig_chat_limit = settings.CHAT_RATE_LIMIT_PER_MINUTE
    orig_upload_limit = settings.UPLOAD_RATE_LIMIT_PER_MINUTE
    
    settings.API_KEY = ""
    settings.MAX_DATASET_ROWS = 100000
    settings.MAX_DATASET_COLUMNS = 200
    settings.MAX_UPLOAD_SIZE_MB = 50
    settings.MAX_PROMPT_LENGTH = 2000
    settings.ENVIRONMENT = "testing"
    settings.CHAT_RATE_LIMIT_PER_MINUTE = 1000
    settings.UPLOAD_RATE_LIMIT_PER_MINUTE = 1000
    
    yield
    
    # Restore original settings
    settings.API_KEY = orig_api
    settings.MAX_DATASET_ROWS = orig_rows
    settings.MAX_DATASET_COLUMNS = orig_cols
    settings.MAX_UPLOAD_SIZE_MB = orig_size
    settings.MAX_PROMPT_LENGTH = orig_prompt
    settings.ENVIRONMENT = orig_env
    settings.CHAT_RATE_LIMIT_PER_MINUTE = orig_chat_limit
    settings.UPLOAD_RATE_LIMIT_PER_MINUTE = orig_upload_limit

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
