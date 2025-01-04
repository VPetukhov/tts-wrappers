import io
from abc import ABC, abstractmethod

from google.cloud import texttospeech as gtts
from speechkit import configure_credentials, creds, model_repository
import pydub
import requests


class Synthesizer(ABC):
    """Base class for all text-to-speech synthesizers.
    
    This abstract class defines the common interface that all TTS synthesizers must implement.
    Each implementation provides a unified way to convert text to speech while handling
    service-specific details internally.
    """
    
    @abstractmethod
    async def synthesize_text(self, text: str, **kwargs) -> pydub.AudioSegment:
        """Synthesize text to speech.
        
        Args:
            text: Text to synthesize. The text should be in the language supported by
                 the specific synthesizer configuration.
            **kwargs: Additional synthesis parameters specific to each service.
                     See concrete implementations for supported parameters.
            
        Returns:
            AudioSegment with the synthesized speech. The audio format and quality
            may vary between services but will always be a pydub.AudioSegment instance
            that can be further processed or saved to a file.
            
        Raises:
            Various exceptions depending on the specific service implementation.
            Common exceptions include authentication errors, network errors,
            and invalid parameter errors.
        """
        pass


class YandexSynthesizer(Synthesizer):
    """Yandex SpeechKit synthesizer implementation.
    
    This class provides text-to-speech synthesis using Yandex's SpeechKit service.
    It supports multiple voices and languages, with particular strength in Russian synthesis.
    
    Args:
        api_key: Yandex API key (IAM token)
        folder_id: Yandex Cloud folder ID
        language_code: Language code in BCP-47 format (default: 'ru-RU')
        voice_id: Voice identifier (default: 'lera')
        speaking_rate: Speech rate multiplier, 1.0 is normal speed (default: 1.0)
    """
    def __init__(self, api_key: str, folder_id: str, language_code: str = 'ru-RU', voice_id: str = "lera", speaking_rate: float = 1.0):
        configure_credentials(
            yandex_credentials=creds.YandexCredentials(
                iam_token=api_key
            )
        )

        model = model_repository.synthesis_model()
        model._custom_headers = [('x-folder-id', folder_id)]
        model.voice = voice_id
        model.speed = speaking_rate
        self.model = model

    async def synthesize_text(self, text: str):
        return self.model.synthesize(text)


class GoogleSynthesizer(Synthesizer):
    """Google Cloud Text-to-Speech synthesizer implementation.
    
    This class provides text-to-speech synthesis using Google Cloud TTS service.
    It supports a wide range of languages and voices, including WaveNet voices
    for higher quality synthesis. Also supports SSML for fine-grained control.
    
    Args:
        voice_id: Voice name (default: 'en-US-Polyglot-1')
        language_code: Language code in BCP-47 format (default: 'en-us')
        speaking_rate: Speech rate multiplier, 1.0 is normal speed (default: 1.0)
        secret_file: Path to Google Cloud service account key JSON file
    """
    def __init__(
        self, voice_id: str = "en-US-Polyglot-1", language_code: str = "en-us", speaking_rate: float = 1.0, 
        secret_file: str = "secrets/service_account_key.json"
    ):
        self.client = gtts.TextToSpeechAsyncClient = (
            gtts.TextToSpeechAsyncClient.from_service_account_file(secret_file)
        )
        self.speaking_rate = speaking_rate
        self.voice = gtts.VoiceSelectionParams(name=voice_id, language_code=language_code)

    async def synthesize_text(self, text: str, ssml: bool = False):
        # Set the text input to be synthesized
        if ssml:
            synthesis_input = gtts.SynthesisInput(ssml=text)
        else:
            synthesis_input = gtts.SynthesisInput(text=text)

        # Select the type of audio file you want returned
        audio_config = gtts.AudioConfig(
            audio_encoding=gtts.AudioEncoding.MP3,
            speaking_rate=self.speaking_rate,
        )

        # Perform the text-to-speech request on the text input with the selected
        # voice parameters and audio file type
        response = await self.client.synthesize_speech(
            input=synthesis_input, voice=self.voice, audio_config=audio_config
        )

        b_io = io.BytesIO(response.audio_content)
        return pydub.AudioSegment.from_mp3(b_io)


class ElevenlabsSynthesizer(Synthesizer):
    """ElevenLabs synthesizer implementation.
    
    This class provides text-to-speech synthesis using ElevenLabs' API.
    ElevenLabs specializes in highly realistic and emotional voice synthesis,
    with support for voice cloning and fine-grained control over voice parameters.
    
    Args:
        api_key: ElevenLabs API key
        voice_id: Voice identifier (default: 'y6EK3fBpbyHWYUj9UxcF' - Nay4 voice)
        **kwargs: Additional voice parameters:
            - stability: Voice stability (0-1)
            - similarity_boost: Similarity boost factor (0-1)
            - style: Speaking style (0-1)
            - use_speaker_boost: Whether to use speaker boost
    """
    def __init__(self, api_key: str, voice_id: str = "y6EK3fBpbyHWYUj9UxcF", **kwargs):
        # Nay4 voice by default
        self.headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": api_key
        }
        self.url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        self._chunk_size = 1024
        self._params = kwargs

    async def synthesize_text(self, text: str):
        if text.strip() == text: # Simingly, leads to fewer artifacts
            text = " " + text + " "

        voice_settings = {
            "stability": 0.7,
            "similarity_boost": 0.7,
            "style": 0.4,
            "use_speaker_boost": True
        }

        if not " " in text.strip(): # Synthesis works worse with single words
            voice_settings = {
                "stability": 1.0,
                "similarity_boost": 1.0,
                "style": 0.0,
                "use_speaker_boost": True
            }

        voice_settings.update(self._params)

        data = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": voice_settings
        }

        for i in range(3):
            try:
                response = requests.post(self.url, json=data, headers=self.headers)
                response.raise_for_status()
                break
            except requests.exceptions.RequestException as e:
                if i == 2:
                    raise e

        b_io = io.BytesIO()
        for chunk in response.iter_content(chunk_size=1024):
            if chunk:
                b_io.write(chunk)

        b_io.seek(0)
        return pydub.AudioSegment.from_mp3(io.BytesIO(b_io.read()))


class ListnrSynthesizer(Synthesizer):
    """Listnr synthesizer implementation.
    
    This class provides text-to-speech synthesis using Listnr's API.
    Listnr offers a range of voices and languages, with support for SSML.
    
    Args:
        api_key: Listnr API key
        voice_id: Voice identifier
        speaking_rate: Speech rate multiplier, 100 is normal speed (default: 100)
    """
    def __init__(self, api_key: str, voice_id: str, speaking_rate: int = 100):
        self.headers = {
            "Content-Type": "application/json",
            "x-listnr-token": api_key
        }
        self.url = "https://bff.listnr.tech/api/tts/v1/convert-text"
        self.voice_id = voice_id
        self.speaking_rate = speaking_rate

    async def synthesize_text(self, text: str, ssml: bool = False):
        # Even though it works with SSML natively, it mostly ignores the tags
        # So it's better to use plain text
        if not ssml:
            text = f"<speak>{text}</speak>"

        data = {
            "ssml": text,
            "voice": self.voice_id,
            "globalSpeed": f"{self.speaking_rate}"
        }

        for i in range(3):
            try:
                response = requests.post(self.url, json=data, headers=self.headers)
                response.raise_for_status()
                break
            except requests.exceptions.RequestException as e:
                if i == 2:
                    raise e

        # return response

        url = response.json()["url"]
        audio_resp = requests.get(url)
        audio_resp.raise_for_status()
        return pydub.AudioSegment.from_file(io.BytesIO(audio_resp.content), format="mp3")


class MurfSynthesizer(Synthesizer):
    """Murf synthesizer implementation.
    
    This class provides text-to-speech synthesis using Murf's API.
    Murf offers a range of voices and languages, with support for fine-grained control.
    
    Args:
        api_key: Murf API key
        voice_id: Voice identifier
    """
    def __init__(self, api_key: str, voice_id: str):
        self.headers = {
            "Content-Type": "application/json",
            "token": api_key
        }
        self.url = "https://api.murf.ai/v1/speech/generate"
        self.voice_id = voice_id
        self._chunk_size = 1024

    async def synthesize_text(self, text: str):
        data = {
            "text": text,
            "voiceId": self.voice_id,
            "format": "WAV",
            "channelType": "MONO",
            "sampleRate": "_24K"
        }

        for i in range(3):
            try:
                response = requests.post(self.url, json=data, headers=self.headers)
                response.raise_for_status()
                break
            except requests.exceptions.RequestException as e:
                if i == 2:
                    raise e

        return response

        # b_io = io.BytesIO()
        # for chunk in response.iter_content(chunk_size=1024):
        #     if chunk:
        #         b_io.write(chunk)

        # b_io.seek(0)
        # return pydub.AudioSegment.from_mp3(io.BytesIO(b_io.read()))
