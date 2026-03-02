import logging 
import sys 
from pathlib import Path 
from datetime import datetime 
 
from src.config import LOGS_DIR 
 
def setup_logger(name="meeting_assistant"): 
    logger = logging.getLogger(name) 
    logger.setLevel(logging.DEBUG) 
 
    formatter = logging.Formatter( 
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s', 
        datefmt='%Y-%m-%d %H:%M:%S' 
    ) 
 
    log_file = LOGS_DIR / f"meeting_{datetime.now().strftime('%Y%m%d')}.log" 
    file_handler = logging.FileHandler(log_file, encoding='utf-8') 
    file_handler.setLevel(logging.DEBUG) 
    file_handler.setFormatter(formatter) 
 
    console_handler = logging.StreamHandler(sys.stdout) 
    console_handler.setLevel(logging.INFO) 
    console_handler.setFormatter(formatter) 
 
    logger.addHandler(file_handler) 
    logger.addHandler(console_handler) 
    return logger 
