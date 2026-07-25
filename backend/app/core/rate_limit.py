"""
backend/app/core/rate_limit.py — Central SlowAPI Rate Limiter Instance
========================================================================
Provides IP-based rate limiting across FastAPI endpoints to prevent
brute-force attacks and Denial of Service (DoS) exploits.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address, default_limits=["100/minute"])
