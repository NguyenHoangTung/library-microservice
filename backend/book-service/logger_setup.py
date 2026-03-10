import logging
import json
from datetime import datetime
import contextvars
correlation_id_ctx = contextvars.ContextVar('correlation_id', default='MISSING')

class JsonFormatter(logging.Formatter):
    """
    Format log records as JSON objects with Correlation ID
    """
    def format(self, record):
        log_record = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "name": record.name,
            "message": record.getMessage(),
            "correlation_id": correlation_id_ctx.get()
        }
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
            
        return json.dumps(log_record)

def setup_logging(service_name: str):
    """
    Setup JSON logging for the entire application
    """
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        
    logHandler = logging.StreamHandler()
    formatter = JsonFormatter()
    logHandler.setFormatter(formatter)
    logger.addHandler(logHandler)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("aiokafka").setLevel(logging.WARNING)
    
    logger.info(f"Initialized JSON logging for {service_name}")
