from celery import Celery
from app.config import settings

# Initialize Celery with Redis broker and backend from config
celery = Celery(
    "app",
    broker=settings.REDIS_URL,  # e.g., redis://redis:6379/0
    backend=settings.REDIS_URL
)

# Auto-discover tasks from app package submodules
celery.autodiscover_tasks(['app'])

@celery.task()
def test_task(x, y):
    return x + y
