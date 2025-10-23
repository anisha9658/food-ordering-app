# app/services/speech_service.py
import speech_recognition as sr
import pyttsx3
import io
import tempfile
import asyncio
from typing import Optional, Dict
import soundfile as sf
import numpy as np
from pydub import AudioSegment
import webrtcvad

class SpeechService:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.tts_engine = pyttsx3.init()
        
        # Configure TTS
        self.tts_engine.setProperty('rate', 150)  # Speed
        self.tts_engine.setProperty('volume', 0.9)  # Volume
        
        # Adjust for ambient noise
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source)
    
    def speech_to_text_from_audio_file(self, audio_file) -> Dict:
        """Convert uploaded audio file to text"""
        try:
            # Handle different audio formats
            audio_data = self._process_audio_file(audio_file)
            
            # Use Google Speech Recognition
            try:
                text = self.recognizer.recognize_google(audio_data, language='en-US')
                return {
                    'success': True,
                    'text': text,
                    'confidence': 0.95,  # Google API doesn't return confidence
                    'method': 'google'
                }
            except sr.UnknownValueError:
                return {
                    'success': False,
                    'error': 'Could not understand the audio',
                    'text': '',
                    'method': 'google'
                }
            except sr.RequestError as e:
                # Fallback to other recognition engines
                return self._fallback_recognition(audio_data)
                
        except Exception as e:
            return {
                'success': False,
                'error': f'Audio processing failed: {str(e)}',
                'text': '',
                'method': 'error'
            }
    
    def speech_to_text_real_time(self, duration: int = 5) -> Dict:
        """Capture real-time speech and convert to text"""
        try:
            print("Listening for speech...")
            
            with self.microphone as source:
                # Listen for audio with timeout
                audio = self.recognizer.listen(source, timeout=duration, phrase_time_limit=duration)
            
            try:
                text = self.recognizer.recognize_google(audio, language='en-US')
                return {
                    'success': True,
                    'text': text,
                    'confidence': 0.95,
                    'method': 'google_realtime'
                }
            except sr.UnknownValueError:
                return {
                    'success': False,
                    'error': 'Could not understand the audio',
                    'text': '',
                    'method': 'google_realtime'
                }
            except sr.RequestError:
                return self._fallback_recognition(audio)
                
        except sr.WaitTimeoutError:
            return {
                'success': False,
                'error': 'No speech detected within time limit',
                'text': '',
                'method': 'timeout'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Real-time speech recognition failed: {str(e)}',
                'text': '',
                'method': 'error'
            }
    
    def _process_audio_file(self, audio_file) -> sr.AudioData:
        """Process different audio file formats"""
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
            temp_file.write(audio_file.read())
            temp_path = temp_file.name
        
        try:
            # Convert to WAV if needed
            audio = AudioSegment.from_file(temp_path)
            audio = audio.set_frame_rate(16000).set_channels(1)  # Standardize
            
            # Convert to WAV format in memory
            wav_io = io.BytesIO()
            audio.export(wav_io, format="wav")
            wav_io.seek(0)
            
            # Create AudioData object
            with sr.AudioFile(wav_io) as source:
                audio_data = self.recognizer.record(source)
            
            return audio_data
            
        finally:
            import os
            os.unlink(temp_path)  # Clean up temp file
    
    def _fallback_recognition(self, audio_data: sr.AudioData) -> Dict:
        """Fallback recognition methods"""
        # Try Sphinx (offline)
        try:
            text = self.recognizer.recognize_sphinx(audio_data)
            return {
                'success': True,
                'text': text,
                'confidence': 0.7,  # Lower confidence for offline
                'method': 'sphinx_offline'
            }
        except sr.UnknownValueError:
            return {
                'success': False,
                'error': 'All speech recognition methods failed',
                'text': '',
                'method': 'all_failed'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Fallback recognition failed: {str(e)}',
                'text': '',
                'method': 'fallback_error'
            }
    
    def text_to_speech(self, text: str) -> Dict:
        """Convert text to speech"""
        try:
            self.tts_engine.say(text)
            self.tts_engine.runAndWait()
            return {
                'success': True,
                'message': 'Text converted to speech successfully'
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Text-to-speech failed: {str(e)}'
            }
    
    def is_speech_detected(self, audio_file) -> bool:
        """Detect if audio contains speech using VAD"""
        try:
            # Simple voice activity detection
            audio_data = self._process_audio_file(audio_file)
            
            # Convert to numpy array for analysis
            audio_np = np.frombuffer(audio_data.frame_data, dtype=np.int16)
            
            # Simple energy-based detection
            energy = np.sum(audio_np ** 2) / len(audio_np)
            return energy > 1000000  # Threshold for speech detection
            
        except Exception:
            return True  # Assume speech if detection fails

# Initialize speech service
speech_service = SpeechService()
