import io
import requests
import pydub


class ModelsLabSynthesizer:
    """ModelsLab synthesizer implementation.
    
    This class provides text-to-speech synthesis using ModelsLab's TTS API.
    ModelsLab offers a variety of voice options and supports multiple languages.
    
    Args:
        api_key: ModelsLab API key
        voice_id: Voice identifier (default: 'male1')
        language_code: Language code for the voice (default: 'en-us')
        speaking_rate: Speech rate multiplier, 1.0 is normal speed (default: 1.0)
    """
    
    # Available voices
    VOICES = {
        'male1': 'male1',
        'male2': 'male2', 
        'female1': 'female1',
        'female2': 'female2',
    }
    
    def __init__(
        self, 
        api_key: str, 
        voice_id: str = 'male1',
        language_code: str = 'en-us',
        speaking_rate: float = 1.0
    ):
        self.api_key = api_key
        self.voice_id = voice_id
        self.language_code = language_code
        self.speaking_rate = speaking_rate
        self.url = "https://api.modelslab.com/v1/tts"
        self._chunk_size = 1024

    async def synthesize_text(self, text: str):
        """Synthesize text to speech using ModelsLab API.
        
        Args:
            text: Text to synthesize
            
        Returns:
            AudioSegment with the synthesized speech
        """
        headers = {
            "Content-Type": "application/json"
        }
        
        data = {
            "text": text,
            "voice_id": self.voice_id,
            "language": self.language_code,
            "speed": self.speaking_rate,
            "key": self.api_key
        }
        
        for i in range(3):
            try:
                response = requests.post(self.url, json=data, headers=headers)
                response.raise_for_status()
                break
            except requests.exceptions.RequestException as e:
                if i == 2:
                    raise e
        
        b_io = io.BytesIO()
        for chunk in response.iter_content(chunk_size=self._chunk_size):
            if chunk:
                b_io.write(chunk)
        
        b_io.seek(0)
        return pydub.AudioSegment.from_mp3(io.BytesIO(b_io.read()))
