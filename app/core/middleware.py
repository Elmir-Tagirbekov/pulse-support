import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


logger = logging.getLogger(__name__)


class RequestTrackingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        request_id = str(uuid.uuid4())
        start_time = time.perf_counter()

        response = await call_next(request)

        process_time = time.perf_counter() - start_time

        response.headers["X-Request-ID"] = request_id

        logger.info(
            "Request completed | "
            "request_id=%s | "
            "method=%s | "
            "path=%s | "
            "status_code=%s | "
            "process_time=%.4f seconds",
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            process_time
        )

        return response