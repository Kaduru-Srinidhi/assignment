import logging

logger = logging.getLogger("ai_assistant_comparison")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
logger.setLevel(logging.INFO)

def log_info(msg: str):
    logger.info(msg)

def log_error(msg: str):
    logger.error(msg)
