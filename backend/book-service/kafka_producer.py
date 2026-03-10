import json
import logging
from aiokafka import AIOKafkaProducer
from config import settings
from logger_setup import correlation_id_ctx
from aiokafka import AIOKafkaProducer
from config import settings

logger = logging.getLogger(__name__)

producer = None

async def init_kafka_producer():
    global producer
    try:
        producer = AIOKafkaProducer(
            bootstrap_servers=settings.KAFKA_BROKER_URL,
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        await producer.start()
        logger.info(f"Kafka Producer started successfully, connected to {settings.KAFKA_BROKER_URL}")
    except Exception as e:
        logger.error(f"Failed to start Kafka Producer: {e}")
        producer = None

async def close_kafka_producer():
    global producer
    if producer:
        await producer.stop()
        logger.info("Kafka Producer stopped")

async def send_book_created_event(book_id: int):
    global producer
    if not producer:
        logger.warning("Kafka Producer is not initialized. Cannot send event.")
        return
    trace_id = correlation_id_ctx.get()
    
    event = {
        "book_id": book_id,
        "event_type": "BookCreated",
        "correlation_id": trace_id
    }
    try:
        await producer.send_and_wait("book_created", event)
        logger.info(f"Published BookCreated event for book_id: {book_id}")
    except Exception as e:
        logger.error(f"Failed to publish event for book_id {book_id}: {e}")
