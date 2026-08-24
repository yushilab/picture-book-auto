from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
from pathlib import Path
from uuid import uuid4

from dotenv import find_dotenv, load_dotenv
from tencentcloud.common import credential
from tencentcloud.common.http.request import RequestInternal
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.tts.v20190823 import models, tts_client

from ..models import Shot, VoiceSettings

API_HOST = "tts.tencentcloudapi.com"
API_ACTION = "TextToVoice"


class TencentVoiceProvider:
    """Tencent TTS adapter; no provider-specific types leak into the pipeline."""

    name = "tencent"

    def synthesize(self, voice: VoiceSettings, shot: Shot, destination: Path) -> None:
        if voice.voice_type is None:
            raise ValueError("Tencent voice requires voice.voice_type in series.yaml.")
        config = _load_config()
        payload = _payload(voice, shot)
        if config["transport"] == "curl":
            audio = _synthesize_curl(config, payload)
        elif config["transport"] == "auto":
            try:
                audio = _synthesize_sdk(config, payload)
            except Exception:
                audio = _synthesize_curl(config, payload)
        else:
            audio = _synthesize_sdk(config, payload)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(audio)


def _load_config() -> dict[str, str]:
    dotenv_path = find_dotenv(usecwd=True)
    if dotenv_path:
        load_dotenv(dotenv_path)
    config = {
        "secret_id": os.getenv("TENCENTCLOUD_SECRET_ID", "").strip(),
        "secret_key": os.getenv("TENCENTCLOUD_SECRET_KEY", "").strip(),
        "region": os.getenv("TENCENTCLOUD_REGION", "ap-guangzhou").strip() or "ap-guangzhou",
        "transport": os.getenv("TENCENTCLOUD_TTS_TRANSPORT", "sdk").strip().lower() or "sdk",
    }
    missing = [name for name in ("secret_id", "secret_key") if not config[name]]
    if missing:
        raise RuntimeError("Missing Tencent credentials. Set TENCENTCLOUD_SECRET_ID and TENCENTCLOUD_SECRET_KEY in .env or the environment.")
    if config["transport"] not in {"sdk", "curl", "auto"}:
        raise RuntimeError("TENCENTCLOUD_TTS_TRANSPORT must be sdk, curl, or auto.")
    return config


def _payload(voice: VoiceSettings, shot: Shot) -> dict:
    payload = {
        "Text": shot.narration,
        "SessionId": f"video-narrative-{uuid4()}",
        "VoiceType": voice.voice_type,
        "Codec": voice.codec,
        "SampleRate": voice.sample_rate,
        "Speed": voice.speed,
        "Volume": voice.volume,
        "PrimaryLanguage": 1,
        "ProjectId": 0,
        "ModelType": 1,
    }
    emotion = shot.emotion_category or voice.emotion_category
    if emotion:
        payload["EmotionCategory"] = emotion
        payload["EmotionIntensity"] = shot.emotion_intensity or voice.emotion_intensity
    return payload


def _client(config: dict[str, str]) -> tts_client.TtsClient:
    credentials = credential.Credential(config["secret_id"], config["secret_key"])
    return tts_client.TtsClient(credentials, config["region"], ClientProfile())


def _synthesize_sdk(config: dict[str, str], payload: dict) -> bytes:
    request = models.TextToVoiceRequest()
    request.from_json_string(json.dumps(payload, ensure_ascii=False))
    response = _client(config).TextToVoice(request)
    return base64.b64decode(response.Audio)


def _synthesize_curl(config: dict[str, str], payload: dict) -> bytes:
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if not curl:
        raise RuntimeError("cURL was not found. Set TENCENTCLOUD_TTS_TRANSPORT=sdk instead.")
    client = _client(config)
    request = RequestInternal(host=API_HOST, method="POST", uri="/", header={}, data="")
    client._build_req_inter(API_ACTION, payload, request)
    command = [curl, "--silent", "--show-error", "--fail-with-body", "--noproxy", "*", "--ssl-revoke-best-effort", "--connect-timeout", "20", "--max-time", "90", "--request", "POST", f"https://{API_HOST}/"]
    for name, value in request.header.items():
        command.extend(["--header", f"{name}: {value}"])
    command.extend(["--data-binary", "@-"])
    result = subprocess.run(command, input=request.data.encode("utf-8"), capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(f"Tencent cURL request failed ({result.returncode}): {result.stderr.decode('utf-8', errors='replace').strip()}")
    try:
        response = json.loads(result.stdout.decode("utf-8"))["Response"]
    except (json.JSONDecodeError, KeyError) as error:
        raise RuntimeError("Tencent cURL response was not valid JSON.") from error
    if "Error" in response:
        error = response["Error"]
        raise RuntimeError(f"Tencent TTS error {error.get('Code')}: {error.get('Message')}")
    return base64.b64decode(response["Audio"])
