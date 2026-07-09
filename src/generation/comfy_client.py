"""ComfyUI API client for triggering, polling, and downloading images."""

import json
import time
import uuid
import requests
from pathlib import Path
from typing import Optional
from io import BytesIO
from PIL import Image
from src.contracts.errors import ErrorCode
from src.config.settings import settings


class ComfyUIClient:
    """Minimal ComfyUI HTTP client."""

    def __init__(self, base_url: str = ""):
        self.base_url = (base_url or settings.COMFYUI_BASE_URL).rstrip("/")
        self.timeout = settings.COMFYUI_TIMEOUT_SECONDS

    def _prompt_endpoint(self) -> str:
        return f"{self.base_url}/prompt"

    def _history_endpoint(self, prompt_id: str) -> str:
        return f"{self.base_url}/history/{prompt_id}"

    def _view_endpoint(self, filename: str, subfolder: str = "", folder_type: str = "") -> str:
        params = f"filename={filename}"
        if subfolder:
            params += f"&subfolder={subfolder}"
        if folder_type:
            params += f"&type={folder_type}"
        return f"{self.base_url}/view?{params}"

    def submit_workflow(self, workflow: dict) -> tuple[Optional[str], Optional[str]]:
        """Submit workflow JSON. Returns (prompt_id, error_or_none)."""
        try:
            payload = {"prompt": workflow, "client_id": str(uuid.uuid4())[:8]}
            resp = requests.post(self._prompt_endpoint(), json=payload, timeout=30)
            data = resp.json()
            if "prompt_id" in data:
                return data["prompt_id"], None
            if "error" in data:
                return None, data["error"]
            if "node_errors" in data:
                return None, json.dumps(data["node_errors"])
            return None, ErrorCode.COMFYUI_UNAVAILABLE.value
        except requests.ConnectionError:
            return None, ErrorCode.COMFYUI_UNAVAILABLE.value
        except Exception as e:
            return None, str(e)

    def wait_for_result(
        self, prompt_id: str, poll_interval: float = 3.0
    ) -> tuple[Optional[dict], Optional[str]]:
        """Poll until generation completes. Returns (result_dict, error_or_none)."""
        elapsed = 0.0
        while elapsed < self.timeout:
            try:
                resp = requests.get(self._history_endpoint(prompt_id), timeout=10)
                data = resp.json()
                if prompt_id in data:
                    return data[prompt_id], None
            except Exception:
                pass
            time.sleep(poll_interval)
            elapsed += poll_interval
        return None, ErrorCode.COMFYUI_TIMEOUT.value

    def generate(self, workflow: dict) -> tuple[Optional[dict], Optional[str]]:
        """Submit and wait until done. Returns (result, error)."""
        prompt_id, err = self.submit_workflow(workflow)
        if err:
            return None, err
        return self.wait_for_result(prompt_id)

    def download_image(
        self, history_entry: dict, save_path: str
    ) -> tuple[bool, Optional[str]]:
        """Download generated images from a history entry and save to save_path.

        Returns (success_bool, error_or_none).
        """
        try:
            outputs = history_entry.get("outputs", {})
            for node_id, node_output in outputs.items():
                images = node_output.get("images", [])
                if images:
                    # Take the first image from the first output node with images
                    img_info = images[0]
                    fn = img_info["filename"]
                    subfolder = img_info.get("subfolder", "")
                    ftype = img_info.get("type", "")

                    url = self._view_endpoint(fn, subfolder, ftype)
                    resp = requests.get(url, timeout=30)
                    resp.raise_for_status()

                    img = Image.open(BytesIO(resp.content))
                    save_dir = Path(save_path).parent
                    save_dir.mkdir(parents=True, exist_ok=True)
                    img.save(save_path)
                    return True, None

            return False, "No images in history output"
        except Exception as e:
            return False, str(e)
