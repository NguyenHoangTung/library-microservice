import json
import logging
import asyncio
from aiokafka import AIOKafkaConsumer
from config import settings
from redis_client import get_redis_client

logger = logging.getLogger(__name__)

consumer = None
consumer_task = None
INVENTORY_KEY_PREFIX = "inventory:book:"

async def consume_messages():
    global consumer
    while True:
        try:
            consumer = AIOKafkaConsumer(
                'book_created',
                bootstrap_servers=settings.KAFKA_BROKER_URL,
                group_id="inventory_group",
                value_deserializer=lambda m: json.loads(m.decode('utf-8')) if m else None,
                auto_offset_reset='earliest'
            )
            await consumer.start()
            logger.info(f"Kafka Consumer connected to {settings.KAFKA_BROKER_URL} successfully")
            break
        except Exception as e:
            logger.warning(f"Kafka not ready, retrying in 5s... Error: {e}")
            await asyncio.sleep(5)

    try:
        async for msg in consumer:
            event = msg.value
            if event and event.get("event_type") == "BookCreated":
                book_id = event.get("book_id")
                trace_id = event.get("correlation_id", "MISSING-FROM-KAFKA")
                from logger_setup import correlation_id_ctx
                token = correlation_id_ctx.set(trace_id)
                
                if book_id is not None:
                    try:
                        redis = await get_redis_client()
                        key = f"{INVENTORY_KEY_PREFIX}{book_id}"
                        await redis.setnx(key, 0)
                        logger.info(f"Kafka Consumer: Initialized inventory for new book_id: {book_id}")
                    except Exception as e:
                        logger.error(f"Kafka Consumer: Error initializing inventory for book {book_id}: {e}")
                correlation_id_ctx.reset(token)
    except asyncio.CancelledError:
        logger.info("Kafka Consumer task cancelled")
    finally:
        await consumer.stop()

async def start_kafka_consumer():
    global consumer_task
    consumer_task = asyncio.create_task(consume_messages())

async def stop_kafka_consumer():
    global consumer_task
    if consumer_task:
        consumer_task.cancel()
        try:
            await consumer_task
        except asyncio.CancelledError:
            pass
