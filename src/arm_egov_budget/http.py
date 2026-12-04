import logging
import time

import requests

from . import config

log = logging.getLogger(__name__)


class Client:
    def __init__(self, delay: float = config.HTTP_DELAY):
        self.session = requests.Session()
        self.session.headers["User-Agent"] = config.USER_AGENT
        self.delay = delay
        self._last = 0.0

    def get(self, url: str, allow_not_found: bool = False, retries: int = config.HTTP_RETRIES, **kwargs) -> requests.Response:
        if retries < 1:
            raise ValueError("retries must be positive")
        last_error = None
        for attempt in range(1, retries + 1):
            wait = self.delay - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            try:
                response = self.session.get(url, timeout=config.HTTP_TIMEOUT, **kwargs)
                self._last = time.monotonic()
                if response.status_code >= 500:
                    raise requests.HTTPError(f"HTTP {response.status_code}", response=response)
                if allow_not_found and response.status_code == 404:
                    return response
                response.raise_for_status()
                return response
            except requests.RequestException as error:
                last_error = error
                self._last = time.monotonic()
                if attempt < retries:
                    time.sleep(3 * attempt)
        raise RuntimeError(f"GET {url} failed after {retries} attempts") from last_error
