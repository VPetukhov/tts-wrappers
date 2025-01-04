from typing import Optional
import langdetect
from dotenv import load_dotenv
import os
import asyncio

from .utils import (
    split_sentences, concatenate_audio
)
from .synthesizers import (
    GoogleSynthesizer,
    YandexSynthesizer,
    ElevenlabsSynthesizer,
    ListnrSynthesizer
)

async def synthesize_audio(
        text: str, synt_type: Optional[str] = None,
        sentence_pause: float = 1.2, par_pause: float = 10.0, **kwargs
    ):
    load_dotenv()
    lang = langdetect.detect(text)
    if lang == "ru":
        lang = "ru-RU"
    else:
        lang = "en-US"

    if synt_type is None:
        synt_type = "google" if lang == "en-US" else "yandex"

    sentences, sent_pauses = split_sentences(text, sent_pause=sentence_pause, par_pause=par_pause)

    if synt_type == "google":
        synthesizer = GoogleSynthesizer(language_code=lang, **kwargs)
    elif synt_type == "yandex":
        folder_id = os.getenv("YANDEX_FOLDER_ID")
        with open("secrets/yandex_iam") as f:
            api_key = f.read().strip()

        synthesizer = YandexSynthesizer(language_code=lang, folder_id=folder_id, api_key=api_key, **kwargs)
    elif synt_type == "elevenlabs":
        api_key = os.getenv("ELEVENLABS_API_KEY")
        synthesizer = ElevenlabsSynthesizer(api_key=api_key, **kwargs)
    elif synt_type == "listnr":
        api_key = os.getenv("LISTNR_API_KEY")
        voice_id = kwargs.get("voice_id", "en-US-Neural2-C")
        speaking_rate = int(kwargs.get("speaking_rate", 0.9) * 100)
        synthesizer = ListnrSynthesizer(api_key=api_key, voice_id=voice_id, speaking_rate=speaking_rate)
    else:
        raise ValueError(f"Unknown synthesizer type: {synt_type}")

    sentence_audios = await asyncio.gather(*[synthesizer.synthesize_text(s) for s in sentences]) # TODO: add logs

    audio = concatenate_audio(sentence_audios, pauses=sent_pauses)

    return audio