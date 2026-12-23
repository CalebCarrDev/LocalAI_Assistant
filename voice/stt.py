import threading
import queue
from typing import Callable, Optional
import sounddevice as sd
import numpy as np


class VoiceInput:
    """
    Speech-to-Text using Whisper (faster-whisper).
    Local transcription with pause/resume support.
    """
    
    def __init__(self, model: str = "base", language: str = "en", device: Optional[int] = None):
        """
        Initialize voice input.
        
        Args:
            model: Whisper model size (tiny, base, small, medium, large)
            language: Language code (en, es, etc.)
            device: Audio device index (None for default use)
        """
        self.model = model
        self.language = language
        self.device = device
        self.model_instance = None
        self.text_queue = queue.Queue()
        self.is_running = False
        self.is_paused = False
        self.callback: Optional[Callable[[str], None]] = None
        self.audio_buffer = []
        self.thread = None
        self.samplerate = 16000
    
    @staticmethod
    def list_devices():
        """List available audio input devices."""
        print("\nAvailable audio input devices:")
        devices = sd.query_devices()
        for i, dev in enumerate(devices):
            if dev['max_input_channels'] > 0:
                print(f"  {i}: {dev['name']} (channels: {dev['max_input_channels']})")
        print()
        
    def _on_transcription(self, text: str):
        """Callback when text is transcribed."""
        if self.callback:
            self.callback(text)
        self.text_queue.put(text)
    
    def start(self, callback: Optional[Callable[[str], None]] = None):
        """
        Start listening for voice input.
        
        Args:
            callback: Function to call with transcribed text
        """
        try:
            from faster_whisper import WhisperModel
            
            self.callback = callback
            # Load model (use CPU for compatibility)
            self.model_instance = WhisperModel(
                self.model,
                device="cpu",
                compute_type="int8"
            )
            
            self.is_running = True
            self.is_paused = False
            
            # Start listening thread
            self.thread = threading.Thread(target=self._listen_loop, daemon=True)
            self.thread.start()
            
        except ImportError:
            raise ImportError(
                "faster-whisper not installed. "
                "Install with: pip install faster-whisper"
            )
        except Exception as e:
            raise RuntimeError(f"Failed to start voice input: {e}")
    
    def _listen_loop(self):
        """Main listening loop with periodic transcription."""
        def audio_callback(indata, frames, time, status):
            """Callback for audio stream."""
            if status:
                print(f"Audio status: {status}")
            if not self.is_paused:
                self.audio_buffer.append(indata.copy())
        
        try:
            with sd.InputStream(
                samplerate=self.samplerate,
                channels=1,
                dtype=np.float32,
                callback=audio_callback,
                device=self.device
            ):
                print("Listening... (speak now)")
                last_transcription_time = 0
                
                while self.is_running:
                    if not self.is_paused:
                        # Every 3 seconds, try to transcribe buffered audio
                        import time
                        current_time = time.time()
                        
                        if current_time - last_transcription_time > 3:
                            if len(self.audio_buffer) > 0:
                                # Concatenate buffer
                                audio_data = np.concatenate(self.audio_buffer, axis=0)
                                audio_data = audio_data.flatten()
                                
                                # Transcribe
                                try:
                                    segments, info = self.model_instance.transcribe(
                                        audio_data,
                                        language=self.language,
                                        beam_size=5
                                    )
                                    
                                    text = " ".join(segment.text for segment in segments).strip()
                                    
                                    if text:
                                        self._on_transcription(text)
                                        print(f"Transcribed: {text}")
                                        self.audio_buffer = []  # Clear buffer after transcription
                                except Exception as e:
                                    print(f"Transcription error: {e}")
                                
                                last_transcription_time = current_time
                            
                        sd.sleep(100)
                    else:
                        sd.sleep(100)
        except Exception as e:
            print(f"Audio error: {e}")
    
    def stop(self):
        """Stop listening."""
        self.is_running = False
        sd.stop()
        
        if self.thread:
            self.thread.join(timeout=2)
        
        self.audio_buffer = []
        self.is_paused = False
    
    def pause(self):
        """Pause listening (useful while AI is speaking)."""
        self.is_paused = True
    
    def resume(self):
        """Resume listening."""
        self.is_paused = False
    
    def get_text(self, timeout: float = 5.0) -> Optional[str]:
        """
        Get transcribed text from queue (blocking).
        
        Args:
            timeout: Seconds to wait for text
            
        Returns:
            Transcribed text or None if timeout
        """
        try:
            return self.text_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def is_active(self) -> bool:
        """Check if actively listening (not paused)."""
        return self.is_running and not self.is_paused
