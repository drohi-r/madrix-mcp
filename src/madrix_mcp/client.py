from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from .config import MadrixConfig


@dataclass
class MadrixClient:
    config: MadrixConfig

    def _request(self, params: dict[str, Any]) -> httpx.Response:
        with httpx.Client(timeout=self.config.timeout_seconds) as client:
            response = client.get(self.config.base_url, params=params)
            response.raise_for_status()
            return response

    def health_check(self) -> dict[str, Any]:
        try:
            response = self._request({"GetProduct": ""})
            return {
                "reachable": True,
                "host": self.config.host,
                "port": self.config.http_port,
                "remote_path": self.config.remote_path,
                "status_code": response.status_code,
                "body_preview": response.text[:120],
            }
        except httpx.HTTPError as exc:
            return {
                "reachable": False,
                "host": self.config.host,
                "port": self.config.http_port,
                "remote_path": self.config.remote_path,
                "error": str(exc),
            }

    def get_function(self, name: str, value: str | None = None) -> dict[str, Any]:
        params = {name: "" if value is None else str(value)}
        response = self._request(params)
        return {
            "function": name,
            "value": value,
            "status_code": response.status_code,
            "text": response.text,
            "url": str(response.request.url),
        }

    def set_function(self, name: str, value: str | int | float) -> dict[str, Any]:
        params = {name: str(value)}
        response = self._request(params)
        return {
            "function": name,
            "value": value,
            "status_code": response.status_code,
            "text": response.text,
            "url": str(response.request.url),
        }
