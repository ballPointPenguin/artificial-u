"""Tests for per-backend chunking and Mistral request options."""

import base64
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from artificial_u.audio.speech_processor import SpeechProcessor
from artificial_u.integrations.mistral.tts_client import MistralTTSClient
from artificial_u.integrations.tts.mistral_backend import MistralTTSBackend
from artificial_u.services.tts_service import TTSService

pytestmark = pytest.mark.unit

TEXT = "\n\n".join(["This sentence pads out the lecture text nicely. " * 10] * 8)


@pytest.mark.parametrize("backend_name, longest", [("mistral", 800), ("xai", 4000)])
def test_chunk_size_depends_on_backend(backend_name, longest):
    backend = MagicMock()
    backend.backend_name = backend_name
    backend.text_to_speech.return_value = b"audio"
    service = TTSService(backend=backend)
    service.settings = SimpleNamespace(TTS_MISTRAL_CHUNK_SIZE=800)
    service._fix_mp3_headers = lambda audio: audio

    service.convert_text_to_speech(TEXT, voice_id="v")

    sizes = [len(c.kwargs["text"]) for c in backend.text_to_speech.call_args_list]
    assert longest / 2 < max(sizes) <= longest


@pytest.mark.parametrize(
    "text",
    [
        "Welcome.\n\n" + "A long enough middle paragraph here. " * 3,
        "A long enough middle paragraph here. " * 3 + "\n\nThank you.",
    ],
)
def test_short_opening_and_closing_lines_are_kept(text):
    processor = SpeechProcessor()

    chunks = processor.split_into_chunks(text, max_chunk_size=115)

    assert all(processor.is_valid_chunk(c) for c in chunks)
    assert " ".join(chunks).split() == text.split()


@pytest.mark.parametrize("expressiveness, expected", [(None, {}), (2.0, {"expressiveness": 2.0})])
def test_mistral_request_options(expressiveness, expected):
    client = MistralTTSClient(api_key="k")
    client._client = MagicMock()
    client._client.audio.speech.complete.return_value = SimpleNamespace(
        audio_data=base64.b64encode(b"audio").decode()
    )
    backend = MistralTTSBackend(client=client)
    backend._settings = SimpleNamespace(
        TTS_MISTRAL_MODEL="configured", TTS_MISTRAL_EXPRESSIVENESS=expressiveness
    )

    backend.text_to_speech("Hello class", voice_id="v", model_id="override")

    assert client._client.audio.speech.complete.call_args.kwargs == {
        "model": "override",
        "input": "Hello class",
        "voice_id": "v",
        "response_format": "mp3",
        **expected,
    }
