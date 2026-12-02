from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address, default_limits=["300/minute"])

LOGIN_LIMIT = "10/minute"
AI_LIMIT = "30/minute"
