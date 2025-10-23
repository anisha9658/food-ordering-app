# frontend/components/voice_recorder.py
import streamlit as st
import sounddevice as sd
import numpy as np
import io
import wave
import tempfile
from scipy.io.wavfile import write
import requests

class VoiceRecorder:
    def __init__(self, api_base_url: str = "http://localhost:8000"):
        self.api_base_url = api_base_url
        self.sample_rate = 44100
        self.channels = 1
        
    def record_audio_widget(self):
        """Create voice recording widget"""
        st.subheader("🎤 Voice Order")
        
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            if st.button("🔴 Start Recording", key="start_record"):
                st.session_state.recording = True
                st.session_state.audio_data = []
        
        with col2:
            if st.button("⏹️ Stop Recording", key="stop_record"):
                st.session_state.recording = False
        
        with col3:
            if st.button("📤 Upload Audio File", key="upload_audio"):
                self.upload_audio_file()
        
        # Recording status
        if hasattr(st.session_state, 'recording') and st.session_state.recording:
            st.warning("🔴 Recording in progress... Click 'Stop Recording' when done.")
            
            # Record audio (this is a simplified version)
            # In production, you'd use more sophisticated audio handling
            duration = st.slider("Recording duration (seconds)", 1, 10, 5)
            
            if st.button("🎙️ Capture Audio", key="capture"):
                audio_data = self.record_audio(duration)
                if audio_data is not None:
                    st.session_state.recorded_audio = audio_data
                    st.success("Audio captured successfully!")
        
        # Process recorded audio
        if hasattr(st.session_state, 'recorded_audio'):
            if st.button("🔊 Convert Speech to Text", key="convert_speech"):
                self.process_recorded_audio()
    
    def record_audio(self, duration: int) -> np.ndarray:
        """Record audio using sounddevice"""
        try:
            st.info(f"Recording for {duration} seconds...")
            audio_data = sd.rec(int(duration * self.sample_rate), 
                              samplerate=self.sample_rate, 
                              channels=self.channels, 
                              dtype=np.int16)
            sd.wait()  # Wait for recording to complete
            return audio_data
        except Exception as e:
            st.error(f"Recording failed: {str(e)}")
            return None
    
    def upload_audio_file(self):
        """Handle audio file upload"""
        uploaded_file = st.file_uploader(
            "Choose an audio file",
            type=['wav', 'mp3', 'flac', 'm4a', 'ogg'],
            key="audio_upload"
        )
        
        if uploaded_file is not None:
            st.audio(uploaded_file, format='audio/wav')
            
            if st.button("🔊 Convert Uploaded Audio to Text", key="convert_upload"):
                self.process_uploaded_audio(uploaded_file)
    
    def process_recorded_audio(self):
        """Process recorded audio"""
        if hasattr(st.session_state, 'recorded_audio'):
            try:
                # Convert numpy array to WAV file
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                    write(temp_file.name, self.sample_rate, st.session_state.recorded_audio)
                    
                    # Send to speech service
                    with open(temp_file.name, 'rb') as audio_file:
                        files = {'audio_file': audio_file}
                        response = requests.post(f"{self.api_base_url}/speech/convert", files=files)
                    
                    if response.status_code == 200:
                        result = response.json()
                        if result['success']:
                            st.success(f"🎯 Recognized Text: **{result['text']}**")
                            
                            # Automatically process the recognized text
                            self.process_recognized_text(result['text'])
                        else:
                            st.error(f"Speech recognition failed: {result['error']}")
                    else:
                        st.error("Failed to connect to speech service")
                        
            except Exception as e:
                st.error(f"Audio processing failed: {str(e)}")
    
    def process_uploaded_audio(self, uploaded_file):
        """Process uploaded audio file"""
        try:
            files = {'audio_file': uploaded_file}
            response = requests.post(f"{self.api_base_url}/speech/convert", files=files)
            
            if response.status_code == 200:
                result = response.json()
                if result['success']:
                    st.success(f"🎯 Recognized Text: **{result['text']}**")
                    
                    # Automatically process the recognized text
                    self.process_recognized_text(result['text'])
                else:
                    st.error(f"Speech recognition failed: {result['error']}")
            else:
                st.error("Failed to connect to speech service")
                
        except Exception as e:
            st.error(f"Audio processing failed: {str(e)}")
    
    def process_recognized_text(self, text: str):
        """Process recognized text as if it were typed"""
        # Add to chat history
        if 'chat_history' not in st.session_state:
            st.session_state.chat_history = []
        
        st.session_state.chat_history.append({
            "role": "user",
            "content": f"🎤 {text}",
            "method": "voice"
        })
        
        # Send to AI agent
        try:
            response = requests.post(f"{self.api_base_url}/chat", 
                                   json={"message": text})
            
            if response.status_code == 200:
                result = response.json()
                if result['success']:
                    ai_response = result['response']
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": ai_response['message'],
                        "recommendations": ai_response.get('recommendations', [])
                    })
                    
                    # Rerun to update chat display
                    st.rerun()
                else:
                    st.error("Failed to get AI response")
            else:
                st.error("Failed to connect to AI service")
                
        except Exception as e:
            st.error(f"Failed to process recognized text: {str(e)}")

# Initialize voice recorder
voice_recorder = VoiceRecorder()
