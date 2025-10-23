from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
import tempfile
import speech_recognition as sr
from pydub import AudioSegment
from pathlib import Path
import subprocess
import shutil

# === ENVIRONMENT VARIABLES ===
try:
    from dotenv import load_dotenv
    current_file = Path(__file__)
    project_root = current_file.parent.parent
    env_path = project_root / '.env'
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    pass

os.environ.setdefault('RAPIDAPI_KEY', 'your-rapidapi-key')
os.environ.setdefault('SPOONACULAR_API_KEY', 'your-spoonacular-key')
os.environ.setdefault('GOOGLE_SPEECH_API_KEY', 'your-google-speech-key')

rapidapi_key = os.getenv('RAPIDAPI_KEY')
spoonacular_key = os.getenv('SPOONACULAR_API_KEY')
google_key = os.getenv('GOOGLE_SPEECH_API_KEY')

# === FASTAPI APPLICATION ===
app = FastAPI(
    title="AI Food Ordering Agent with Voice Search",
    description="An intelligent AI-powered food ordering system with speech-to-text capability",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = "default"

# === SPEECH SERVICE CLASS (Robust & Updated) ===
class SpeechService:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.google_api_key = os.getenv('GOOGLE_SPEECH_API_KEY')
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8

    def convert_audio_to_text(self, audio_file) -> dict:
        try:
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                content = audio_file.read()
                temp_file.write(content)
                temp_path = temp_file.name

            wav_path = temp_path.replace('.wav', '_converted.wav')
            try:
                audio = AudioSegment.from_file(temp_path)
                audio = audio.set_frame_rate(16000).set_channels(1)
                audio.export(wav_path, format="wav", codec="pcm_s16le")
            except Exception:
                ffmpeg = shutil.which('ffmpeg')
                if not ffmpeg:
                    return {'success': False, 'error': 'FFmpeg not found in PATH.'}
                try:
                    args = [
                        ffmpeg, "-y", "-i", temp_path,
                        "-ar", "16000", "-ac", "1", "-acodec", "pcm_s16le",
                        wav_path
                    ]
                    subprocess.check_output(args, stderr=subprocess.STDOUT)
                except subprocess.CalledProcessError as ff_exc:
                    return {
                        'success': False,
                        'error': f'Audio conversion failed: {ff_exc.output.decode("utf-8")}',
                        'method': 'ffmpeg_error'
                    }

            try:
                with sr.AudioFile(wav_path) as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio_data = self.recognizer.record(source)
            except Exception as e:
                return {'success': False, 'error': f'Audio decoding failed: {str(e)}'}

            # Try Google Speech
            if self.google_api_key:
                try:
                    text = self.recognizer.recognize_google(audio_data, key=self.google_api_key)
                    return {
                        'success': True,
                        'text': text,
                        'method': 'google_cloud',
                        'confidence': 0.95
                    }
                except sr.UnknownValueError:
                    pass
                except sr.RequestError:
                    pass

            try:
                text = self.recognizer.recognize_google(audio_data)
                return {
                    'success': True,
                    'text': text,
                    'method': 'google_free',
                    'confidence': 0.90
                }
            except sr.UnknownValueError:
                pass
            except sr.RequestError:
                pass

            try:
                text = self.recognizer.recognize_sphinx(audio_data)
                return {
                    'success': True,
                    'text': text,
                    'method': 'offline_sphinx',
                    'confidence': 0.7
                }
            except sr.UnknownValueError:
                return {
                    'success': False,
                    'error': 'Could not understand the audio. Please speak clearly and try again.',
                    'method': 'all_failed'
                }
            except sr.RequestError:
                return {
                    'success': False,
                    'error': 'Speech recognition service error. Please try again.',
                    'method': 'sphinx_error'
                }
        except Exception as e:
            return {
                'success': False,
                'error': f'File processing error: {str(e)}',
                'method': 'file_error'
            }
        finally:
            try:
                if 'temp_path' in locals() and os.path.exists(temp_path):
                    os.unlink(temp_path)
                if 'wav_path' in locals() and os.path.exists(wav_path):
                    os.unlink(wav_path)
            except Exception:
                pass

# === FOOD SERVICE CLASS (FULL WITH EXTRAS) ===
class FoodService:
    def __init__(self):
        self.rapidapi_key = os.getenv('RAPIDAPI_KEY')
        self.spoonacular_key = os.getenv('SPOONACULAR_API_KEY')

    def search_food_data(self, query: str) -> dict:
        query_lower = query.lower()
        # Enhanced matching - add your own keywords/dishes as need be
        if any(word in query_lower for word in ['pasta', 'spaghetti', 'linguine', 'penne', 'lasagna', 'alfredo', 'carbonara']):
            return {
                "success": True,
                "source": "enhanced_mock",
                "data": self.get_pasta_data(query)
            }
        elif any(word in query_lower for word in ['pizza', 'margherita', 'pepperoni']):
            return {
                "success": True,
                "source": "enhanced_mock",
                "data": self.get_pizza_data(query)
            }
        elif any(word in query_lower for word in ['biryani', 'rice', 'pulao', 'dum']):
            return {
                "success": True,
                "source": "enhanced_mock",
                "data": self.get_biryani_data(query)
            }
        elif any(word in query_lower for word in ['burger', 'sandwich', 'mcchicken']):
            return {
                "success": True,
                "source": "enhanced_mock",
                "data": self.get_burger_data(query)
            }
        elif any(word in query_lower for word in ['vegetarian', 'veg', 'veggie', 'paneer']):
            return {
                "success": True,
                "source": "enhanced_mock",
                "data": self.get_vegetarian_data(query)
            }
        elif any(word in query_lower for word in ['chinese', 'noodles', 'fried rice', 'chowmein']):
            return {
                "success": True,
                "source": "enhanced_mock",
                "data": self.get_chinese_data(query)
            }
        else:
            return {
                "success": True,
                "source": "enhanced_mock",
                "data": self.get_general_food_data(query)
            }

    def get_pasta_data(self, query: str) -> list:
        pasta_items = [
            {
                'id': 'pasta_001',
                'name': 'Chicken Alfredo Pasta',
                'description': 'Creamy white sauce pasta with grilled chicken and herbs',
                'price': 280,
                'currency': 'INR',
                'restaurant': 'Italian Bistro',
                'cuisine': 'Italian',
                'rating': 4.4,
                'delivery_time': 25,
                'vegetarian': False,
                'source': 'enhanced_mock'
            },
            {
                'id': 'pasta_002',
                'name': 'Penne Arrabbiata',
                'description': 'Spicy tomato-based pasta with garlic and red chilies',
                'price': 220,
                'currency': 'INR',
                'restaurant': 'Pasta Corner',
                'cuisine': 'Italian',
                'rating': 4.2,
                'delivery_time': 20,
                'vegetarian': True,
                'source': 'enhanced_mock'
            },
            {
                'id': 'pasta_003',
                'name': 'Mushroom Carbonara',
                'description': 'Rich creamy pasta with mushrooms and parmesan cheese',
                'price': 320,
                'currency': 'INR',
                'restaurant': "Romano's",
                'cuisine': 'Italian',
                'rating': 4.6,
                'delivery_time': 30,
                'vegetarian': True,
                'source': 'enhanced_mock'
            },
            {
                'id': 'pasta_004',
                'name': 'Spaghetti Bolognese',
                'description': 'Classic meat sauce pasta with ground beef and herbs',
                'price': 300,
                'currency': 'INR',
                'restaurant': 'Italian Bistro',
                'cuisine': 'Italian',
                'rating': 4.3,
                'delivery_time': 25,
                'vegetarian': False,
                'source': 'enhanced_mock'
            }
        ]
        if any(word in query.lower() for word in ['under', 'below', 'cheap']):
            numbers = [int(s) for s in query.split() if s.isdigit()]
            if numbers:
                max_price = numbers[0]
                pasta_items = [p for p in pasta_items if p['price'] <= max_price]
        return pasta_items

    def get_pizza_data(self, query: str) -> list:
        pizza_data = [
            {
                'id': 'pizza_001',
                'name': 'Margherita Pizza',
                'description': 'Classic Italian pizza with fresh mozzarella, tomatoes, and basil',
                'price': 249,
                'currency': 'INR',
                'restaurant': "Domino's Pizza",
                'cuisine': 'Italian',
                'rating': 4.2,
                'delivery_time': 25,
                'vegetarian': True,
                'source': 'enhanced_mock'
            },
            {
                'id': 'pizza_002',
                'name': 'Chicken Pepperoni Pizza',
                'description': 'Loaded with chicken pepperoni and extra cheese',
                'price': 349,
                'currency': 'INR',
                'restaurant': 'Pizza Hut',
                'cuisine': 'Italian',
                'rating': 4.1,
                'delivery_time': 30,
                'vegetarian': False,
                'source': 'enhanced_mock'
            },
            {
                'id': 'pizza_003',
                'name': 'Farm House Pizza',
                'description': 'Loaded with fresh vegetables - capsicum, mushroom, onion, tomato',
                'price': 289,
                'currency': 'INR',
                'restaurant': 'Pizza Express',
                'cuisine': 'Italian',
                'rating': 4.0,
                'delivery_time': 28,
                'vegetarian': True,
                'source': 'enhanced_mock'
            }
        ]
        if any(word in query.lower() for word in ['under', 'below', 'cheap']):
            numbers = [int(s) for s in query.split() if s.isdigit()]
            if numbers:
                max_price = numbers[0]
                pizza_data = [p for p in pizza_data if p['price'] <= max_price]
        return pizza_data

    def get_biryani_data(self, query: str) -> list:
        return [
            {
                'id': 'biryani_001',
                'name': 'Hyderabadi Chicken Biryani',
                'description': 'Authentic Hyderabadi style chicken biryani with aromatic spices',
                'price': 280,
                'currency': 'INR',
                'restaurant': 'Biryani Blues',
                'cuisine': 'Indian',
                'rating': 4.5,
                'delivery_time': 35,
                'vegetarian': False,
                'source': 'enhanced_mock'
            },
            {
                'id': 'biryani_002',
                'name': 'Veg Dum Biryani',
                'description': 'Fragrant basmati rice cooked with mixed vegetables and spices',
                'price': 220,
                'currency': 'INR',
                'restaurant': 'Paradise Biryani',
                'cuisine': 'Indian',
                'rating': 4.3,
                'delivery_time': 30,
                'vegetarian': True,
                'source': 'enhanced_mock'
            },
            {
                'id': 'biryani_003',
                'name': 'Mutton Biryani',
                'description': 'Traditional mutton biryani with tender meat and long-grain rice',
                'price': 350,
                'currency': 'INR',
                'restaurant': 'Royal Biryani',
                'cuisine': 'Indian',
                'rating': 4.6,
                'delivery_time': 40,
                'vegetarian': False,
                'source': 'enhanced_mock'
            }
        ]

    def get_burger_data(self, query: str) -> list:
        return [
            {
                'id': 'burger_001',
                'name': 'McChicken Burger',
                'description': 'Crispy chicken patty with lettuce and mayonnaise',
                'price': 180,
                'currency': 'INR',
                'restaurant': "McDonald's",
                'cuisine': 'American',
                'rating': 4.1,
                'delivery_time': 20,
                'vegetarian': False,
                'source': 'enhanced_mock'
            },
            {
                'id': 'burger_002',
                'name': 'Maharaja Mac',
                'description': 'Double chicken patty burger with special sauce',
                'price': 220,
                'currency': 'INR',
                'restaurant': "McDonald's",
                'cuisine': 'American',
                'rating': 4.3,
                'delivery_time': 20,
                'vegetarian': False,
                'source': 'enhanced_mock'
            },
            {
                'id': 'burger_003',
                'name': 'Veg Deluxe Burger',
                'description': 'Crispy vegetable patty with cheese and fresh vegetables',
                'price': 150,
                'currency': 'INR',
                'restaurant': 'Burger King',
                'cuisine': 'American',
                'rating': 3.9,
                'delivery_time': 18,
                'vegetarian': True,
                'source': 'enhanced_mock'
            }
        ]

    def get_vegetarian_data(self, query: str) -> list:
        return [
            {
                'id': 'veg_001',
                'name': 'Paneer Tikka Masala',
                'description': 'Grilled paneer cubes in rich tomato-based curry',
                'price': 280,
                'currency': 'INR',
                'restaurant': 'Veg Delight',
                'cuisine': 'Indian',
                'rating': 4.4,
                'delivery_time': 25,
                'vegetarian': True,
                'source': 'enhanced_mock'
            },
            {
                'id': 'veg_002',
                'name': 'Margherita Pizza',
                'description': 'Classic vegetarian pizza with fresh mozzarella and basil',
                'price': 249,
                'currency': 'INR',
                'restaurant': "Domino's Pizza",
                'cuisine': 'Italian',
                'rating': 4.2,
                'delivery_time': 25,
                'vegetarian': True,
                'source': 'enhanced_mock'
            },
            {
                'id': 'veg_003',
                'name': 'Veg Hakka Noodles',
                'description': 'Stir-fried noodles with mixed vegetables and sauces',
                'price': 180,
                'currency': 'INR',
                'restaurant': 'Chinese Garden',
                'cuisine': 'Chinese',
                'rating': 4.0,
                'delivery_time': 22,
                'vegetarian': True,
                'source': 'enhanced_mock'
            }
        ]

    def get_chinese_data(self, query: str) -> list:
        return [
            {
                'id': 'chinese_001',
                'name': 'Chicken Fried Rice',
                'description': 'Wok-fried rice with chicken, vegetables and soy sauce',
                'price': 200,
                'currency': 'INR',
                'restaurant': 'Chinese Garden',
                'cuisine': 'Chinese',
                'rating': 4.2,
                'delivery_time': 20,
                'vegetarian': False,
                'source': 'enhanced_mock'
            },
            {
                'id': 'chinese_002',
                'name': 'Veg Hakka Noodles',
                'description': 'Stir-fried noodles with mixed vegetables',
                'price': 180,
                'currency': 'INR',
                'restaurant': 'Dragon Palace',
                'cuisine': 'Chinese',
                'rating': 4.0,
                'delivery_time': 22,
                'vegetarian': True,
                'source': 'enhanced_mock'
            }
        ]

    def get_general_food_data(self, query: str) -> list:
        return [
            {
                'id': 'general_001',
                'name': 'Butter Chicken with Naan',
                'description': 'Creamy tomato-based chicken curry served with butter naan',
                'price': 320,
                'currency': 'INR',
                'restaurant': 'Punjabi Dhaba',
                'cuisine': 'North Indian',
                'rating': 4.4,
                'delivery_time': 25,
                'vegetarian': False,
                'source': 'enhanced_mock'
            },
            {
                'id': 'general_002',
                'name': 'Masala Dosa',
                'description': 'Crispy south Indian crepe filled with spiced potato curry',
                'price': 150,
                'currency': 'INR',
                'restaurant': 'South Indian Corner',
                'cuisine': 'South Indian',
                'rating': 4.2,
                'delivery_time': 20,
                'vegetarian': True,
                'source': 'enhanced_mock'
            },
            {
                'id': 'general_003',
                'name': 'Chicken Tikka Roll',
                'description': 'Grilled chicken tikka wrapped in soft roomali roti',
                'price': 180,
                'currency': 'INR',
                'restaurant': 'Roll Express',
                'cuisine': 'Indian',
                'rating': 4.0,
                'delivery_time': 15,
                'vegetarian': False,
                'source': 'enhanced_mock'
            }
        ]

# === INITIALIZE SERVICES ===
food_service = FoodService()
speech_service = SpeechService()

# === API ENDPOINTS ===

@app.get("/")
async def root():
    return {
        "message": "AI Food Ordering Agent with Voice Search!",
        "status": "running",
        "version": "2.0.0",
        "features": ["text_search", "voice_search", "food_ordering"],
        "apis_configured": {
            "spoonacular": bool(os.getenv('SPOONACULAR_API_KEY')),
            "rapidapi": bool(os.getenv('RAPIDAPI_KEY')),
            "google_speech": bool(os.getenv('GOOGLE_SPEECH_API_KEY'))
        }
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "message": "Enhanced food recognition and voice search active"
    }

@app.post("/speech-to-text")
async def convert_speech_to_text(audio_file: UploadFile = File(...)):
    allowed_types = [
        'audio/wav', 'audio/mpeg', 'audio/mp3', 'audio/flac',
        'audio/ogg', 'audio/webm', 'audio/x-wav', 'audio/x-m4a'
    ]
    if audio_file.content_type not in allowed_types:
        return {
            "success": False,
            "error": f"Unsupported audio format: {audio_file.content_type}. Supported: WAV, MP3, FLAC, OGG"
        }
    content = await audio_file.read()
    if len(content) > 10 * 1024 * 1024:
        return {
            "success": False,
            "error": "Audio file too large. Maximum size is 10MB."
        }
    await audio_file.seek(0)
    try:
        result = speech_service.convert_audio_to_text(audio_file.file)
        return result
    except Exception as e:
        return {
            "success": False,
            "error": f"Speech processing failed: {str(e)}"
        }

@app.post("/chat")
async def chat(request: ChatMessage):
    user_message = request.message
    food_keywords = [
        'food', 'pizza', 'biryani', 'order', 'restaurant', 'eat', 'hungry',
        'delivery', 'pasta', 'burger', 'vegetarian', 'veg', 'chicken', 'find',
        'show', 'get', 'want', 'need', 'chinese', 'noodles', 'rice'
    ]
    if any(keyword in user_message.lower() for keyword in food_keywords):
        result = food_service.search_food_data(user_message)
        if result['success'] and result['data']:
            food_items = result['data']
            if 'pasta' in user_message.lower():
                context_message = f"🍝 Found {len(food_items)} delicious pasta options for you:"
            elif 'pizza' in user_message.lower():
                if 'under' in user_message.lower() or 'cheap' in user_message.lower():
                    context_message = f"🍕 Found {len(food_items)} pizza options within your budget:"
                else:
                    context_message = f"🍕 Found {len(food_items)} pizza options:"
            elif 'biryani' in user_message.lower():
                context_message = f"🍛 Found {len(food_items)} amazing biryani options:"
            elif 'burger' in user_message.lower():
                context_message = f"🍔 Found {len(food_items)} burger options:"
            elif any(word in user_message.lower() for word in ['vegetarian', 'veg', 'veggie']):
                context_message = f"🥗 Found {len(food_items)} vegetarian options:"
            elif any(word in user_message.lower() for word in ['chinese', 'noodles']):
                context_message = f"🥢 Found {len(food_items)} Chinese food options:"
            else:
                context_message = f"🍽️ Found {len(food_items)} great food options for you:"
            return {
                "success": True,
                "response": {
                    "type": "food_search",
                    "message": context_message,
                    "food_items": food_items,
                    "source": result['source'],
                    "suggestions": [
                        "Tell me more about a specific dish",
                        "Find vegetarian options only",
                        "Show me cheaper alternatives",
                        "Add items to cart"
                    ]
                }
            }
    # Generic suggestion for non-food queries
    return {
        "success": True,
        "response": {
            "type": "general",
            "message": f"I understand you said: '{user_message}'. I can help you find food! Try: 'find pasta', 'pizza options', 'vegetarian food', 'biryani', or use voice search! 🎤",
            "suggestions": [
                "Find pasta dishes",
                "Pizza under 300 rupees",
                "Show vegetarian food",
                "Biryani options",
                "Chinese food",
                "🎤 Try voice search!"
            ]
        }
    }

@app.get("/test-apis")
async def test_apis():
    return {
        "spoonacular_configured": bool(os.getenv('SPOONACULAR_API_KEY')),
        "rapidapi_configured": bool(os.getenv('RAPIDAPI_KEY')),
        "google_speech_configured": bool(os.getenv('GOOGLE_SPEECH_API_KEY')),
        "environment_loaded": True,
        "keys_preview": {
            "rapidapi": os.getenv('RAPIDAPI_KEY', '')[:10] + "..." if os.getenv('RAPIDAPI_KEY') else "Not found",
            "spoonacular": os.getenv('SPOONACULAR_API_KEY', '')[:10] + "..." if os.getenv('SPOONACULAR_API_KEY') else "Not found",
            "google_speech": os.getenv('GOOGLE_SPEECH_API_KEY', '')[:10] + "..." if os.getenv('GOOGLE_SPEECH_API_KEY') else "Not found"
        },
        "speech_service_ready": True
    }

@app.get("/voice-test")
async def voice_test():
    return {
        "message": "Voice search is ready!",
        "supported_formats": ["WAV", "MP3", "FLAC", "OGG", "WebM"],
        "max_file_size": "10MB",
        "recognition_engines": ["Google Cloud", "Google Free", "Sphinx Offline"],
        "status": "active"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
