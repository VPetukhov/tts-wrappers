"""TTS Wrappers - A collection of wrappers for various text-to-speech services.

This package provides a unified interface to multiple text-to-speech services:
- Google Cloud TTS: High-quality multilingual speech synthesis
- Yandex SpeechKit: Russian-focused speech synthesis
- ElevenLabs: Highly realistic and emotional voice synthesis
- Listnr: Natural-sounding voice synthesis
- Murf: Multi-language voice generation

All synthesizers implement a common async interface for text-to-speech conversion,
making it easy to switch between different services or use them in parallel.

Example:
    ```python
    from tts_wrappers.synthesizers import GoogleSynthesizer
    
    synthesizer = GoogleSynthesizer(
        voice_id="en-US-Polyglot-1",
        language_code="en-us",
        secret_file="path/to/service_account_key.json"
    )
    audio = await synthesizer.synthesize_text("Hello, world!")
    ```
"""

from .synthesizers import (
    Synthesizer,
    GoogleSynthesizer,
    YandexSynthesizer,
    ElevenlabsSynthesizer,
    ListnrSynthesizer,
    MurfSynthesizer,
)

from .modelslab_synthesizer import ModelsLabSynthesizer

__version__ = "0.1.0"
