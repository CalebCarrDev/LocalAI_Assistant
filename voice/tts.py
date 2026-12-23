import threading


class VoiceOutput:
    """
    Text-to-Speech using pyttsx3 (offline Windows SAPI5).
    """
    
    def __init__(self, voice_index: int = 0, rate: int = 150, volume: float = 1.0):
        """
        Initialize voice output.
        
        Args:
            voice_index: Index of voice to use (0 = default)
            rate: Speech rate (words per minute, default 150)
            volume: Volume level (0.0 to 1.0, default 1.0)
        """
        self.voice_index = voice_index
        self.rate = rate
        self.volume = volume
        self.engine = None
        self.is_speaking = False
        self._lock = threading.Lock()
        
    def _init_engine(self):
        """Initialize the TTS engine."""
        try:
            import pyttsx3
            
            self.engine = pyttsx3.init()
            
            # Set voice
            voices = self.engine.getProperty('voices')
            if voices and len(voices) > self.voice_index:
                self.engine.setProperty('voice', voices[self.voice_index].id)
            
            # Set rate and volume
            self.engine.setProperty('rate', self.rate)
            self.engine.setProperty('volume', self.volume)
            
            # Register callbacks
            self.engine.connect('started-utterance', self._on_start)
            self.engine.connect('finished-utterance', self._on_finish)
            
        except ImportError:
            raise ImportError(
                "pyttsx3 not installed. "
                "Install with: pip install pyttsx3"
            )
        except Exception as e:
            raise RuntimeError(f"Failed to initialize voice output: {e}")
    
    def _on_start(self, name):
        """Callback when speech starts."""
        with self._lock:
            self.is_speaking = True
    
    def _on_finish(self, name):
        """Callback when speech finishes."""
        with self._lock:
            self.is_speaking = False
    
    def speak(self, text: str, block: bool = True):
        """
        Speak text aloud.
        
        Args:
            text: Text to speak
            block: If True, wait for speech to complete before returning
        """
        if not text or not text.strip():
            return
        
        with self._lock:
            if not self.engine:
                self._init_engine()
        
        if block:
            self.engine.say(text)
            self.engine.runAndWait()
        else:
            # Run in separate thread for non-blocking
            def _speak_thread():
                self.engine.say(text)
                self.engine.runAndWait()
            
            thread = threading.Thread(target=_speak_thread, daemon=True)
            thread.start()
    
    def stop(self):
        """Stop current speech."""
        if self.engine:
            self.engine.stop()
    
    def is_active(self) -> bool:
        """Check if currently speaking."""
        with self._lock:
            return self.is_speaking
    
    def get_available_voices(self):
        """
        Get list of available voices.
        
        Returns:
            List of voice info dictionaries
        """
        if not self.engine:
            self._init_engine()
        
        voices = self.engine.getProperty('voices')
        return [
            {
                'id': voice.id,
                'name': voice.name,
                'languages': getattr(voice, 'languages', [])
            }
            for voice in voices
        ] if voices else []
