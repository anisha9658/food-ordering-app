import streamlit as st
import requests
import tempfile
from audiorecorder import audiorecorder
from pydub.utils import which
from pydub import AudioSegment
import os
import io

# ======= Set FFmpeg path for pydub =======
AudioSegment.converter = which("ffmpeg")
if AudioSegment.converter is None:
    st.warning("⚠️ FFmpeg not found! Voice recording may not work. Please install FFmpeg and add it to PATH.")

API_BASE_URL = "http://localhost:8000"

def main():
    st.set_page_config(
        page_title="AI Food Ordering Agent",
        page_icon="🍕",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    if 'cart_items' not in st.session_state:
        st.session_state.cart_items = []
    if 'wishlist_items' not in st.session_state:
        st.session_state.wishlist_items = []
    if 'current_page' not in st.session_state:
        st.session_state.current_page = "Home"
    if 'audio_bytes' not in st.session_state:
        st.session_state.audio_bytes = None
    
    add_enhanced_css()
    create_top_navbar()
    backend_status = test_backend_connection()

    if st.session_state.current_page == "Home":
        show_home_page(backend_status)
    elif st.session_state.current_page == "Cart":
        show_cart_page()
    elif st.session_state.current_page == "Wishlist":
        show_wishlist_page()

# ======= Add CSS For Styling =======
def add_enhanced_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600;700&display=swap');
    * { font-family: 'Poppins', sans-serif; }
    .main .block-container { padding-top: 1rem; max-width: 1200px; }
    #MainMenu {visibility: hidden;} footer {visibility: hidden;} header {visibility: hidden;}
    .chat-message { margin-bottom: 10px; padding: 10px; border-radius: 10px; max-width: 80%; }
    .user-message { background-color: #d1e7dd; text-align: right; margin-left: 20%; }
    .ai-message { background-color: #f8d7da; text-align: left; margin-right: 20%; }
    .message-icon { font-size: 1.5rem; display: inline-block; vertical-align: middle; }
    .message-content { display: inline-block; max-width: 85%; padding: 5px 10px; vertical-align: middle; }
    .voice-examples .example { margin-bottom: 6px; font-size: 0.95rem; }
    .food-card { background: #fff; border-radius: 12px; box-shadow: 0 2px 8px #eee; padding: 18px; margin-bottom: 18px; min-height: 180px;}
    .food-card h4 { margin-bottom: 4px;}
    </style>
    """, unsafe_allow_html=True)

# ======= Top Navigation Bar =======
def create_top_navbar():
    st.markdown("""
    <div style="background: linear-gradient(90deg, #FF6B6B, #FF8E53); padding: 15px 0; margin: -1rem -1rem 2rem -1rem; border-radius: 0 0 20px 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.1);">
        <div style="text-align: center;">
            <h1 style="color: white; margin: 0; font-size: 2.5rem; font-weight: 700; text-shadow: 2px 2px 4px rgba(0,0,0,0.3);">
                🍕 AI Food Ordering Agent
            </h1>
            <p style="color: rgba(255,255,255,0.9); margin: 5px 0 0 0; font-size: 1.1rem;">
                Order delicious food with voice or text!
            </p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    cart_count = len(st.session_state.cart_items)
    wishlist_count = len(st.session_state.wishlist_items)
    with col1:
        home_type = "primary" if st.session_state.current_page == "Home" else "secondary"
        if st.button("🏠 Home", use_container_width=True, type=home_type):
            st.session_state.current_page = "Home"
            st.rerun()
    with col2:
        cart_type = "primary" if st.session_state.current_page == "Cart" else "secondary"
        if st.button(f"🛒 Cart ({cart_count})", use_container_width=True, type=cart_type):
            st.session_state.current_page = "Cart"
            st.rerun()
    with col3:
        wishlist_type = "primary" if st.session_state.current_page == "Wishlist" else "secondary"
        if st.button(f"💖 Wishlist ({wishlist_count})", use_container_width=True, type=wishlist_type):
            st.session_state.current_page = "Wishlist"
            st.rerun()
    st.markdown("<br>", unsafe_allow_html=True)

# ======= Home Page =======
def show_home_page(backend_status):
    if not backend_status:
        st.error("❌ Cannot connect to backend server")
        st.info("Make sure backend is running on http://localhost:8000")
        return

    st.markdown("""<div class="section-header"><h2>🚀 Quick Order</h2><p>Click on your favorite category to get started!</p></div>""", unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("🍕 Pizza", use_container_width=True, type="secondary"):
            process_quick_query("find pizza options")
    with col2:
        if st.button("🍛 Biryani", use_container_width=True, type="secondary"):
            process_quick_query("show biryani options")
    with col3:
        if st.button("🥗 Vegetarian", use_container_width=True, type="secondary"):
            process_quick_query("vegetarian food options")
    with col4:
        if st.button("🍝 Pasta", use_container_width=True, type="secondary"):
            process_quick_query("pasta dishes")
    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("""<div class="section-header"><h2>🎤 Voice Search</h2><p>Record your order using your microphone!</p></div>""", unsafe_allow_html=True)
    col1, col2 = st.columns([3, 1])
    with col1:
        try:
            audio_data = audiorecorder("Click to record", "Recording...")
        except FileNotFoundError:
            st.error("❌ FFmpeg not found! Please install FFmpeg and add it to PATH.")
            audio_data = None
        if audio_data and len(audio_data) > 0:
            st.success("🎵 Audio recorded successfully!")
            audio_data = audio_data.set_frame_rate(16000).set_channels(1)
            audio_bytes_io = io.BytesIO()
            audio_data.export(audio_bytes_io, format="wav", codec="pcm_s16le")
            audio_bytes_io.seek(0)
            st.audio(audio_bytes_io.read(), format="audio/wav")
            st.session_state.audio_bytes = audio_bytes_io.getvalue()
            if st.button("🧠 Process Voice (Send to Recognition)"):
                process_voice_input(st.session_state.audio_bytes)
    with col2:
        st.markdown("""
        <div class="voice-examples">
            <h4>💬 Voice Examples:</h4>
            <div class="example">🍕 "Find pizza under 300"</div>
            <div class="example">🍛 "Show biryani options"</div>
            <div class="example">🥗 "Vegetarian pasta"</div>
            <div class="example">🥢 "Chinese food"</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""<div class="section-header"><h2>💬 Text Search</h2><p>Type what you're craving!</p></div>""", unsafe_allow_html=True)

    # ================= Chat rendering (Enhanced) =====================
    if st.session_state.chat_history:
        for i, chat in enumerate(st.session_state.chat_history[-3:]):
            with st.container():
                if chat["role"] == "user":
                    st.markdown(f"""
                    <div class="chat-message user-message" style="background:#e6fff2;border-radius:12px;padding:12px 18px;margin:15px 0;">
                        <div style="display:flex;align-items:center;">
                            <span style="font-size:1.5rem;">👤</span>
                            <span style="margin-left:7px;font-size:1.07rem;">{'🎤' if chat.get('method') == 'voice' else '📝'} {chat['content']}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    color_map = {
                        "food_search": "#ffe6ea",
                        "general": "#e3f2fd",
                    }
                    bgc = color_map.get(chat.get("type", "general"), "#f8d7da")
                    st.markdown(f"""
                    <div class="chat-message ai-message" style="background:{bgc};border-radius:14px;padding:16px 22px;margin:14px 0;">
                        <div style="display:flex;align-items:center;">
                            <span style="font-size:2rem;">🤖</span>
                            <span style="margin-left:10px;font-size:1.18rem;"><b>{chat['content'].replace('🤖','')}</b></span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    # Suggestions below bot bubble
                    if "suggestions" in chat and chat["suggestions"]:
                        st.markdown("<div style='margin-bottom:10px;'>", unsafe_allow_html=True)
                        cols = st.columns(len(chat["suggestions"]))
                        for cidx, opt in enumerate(chat["suggestions"]):
                            with cols[cidx]:
                                if st.button(f"💡 {opt}", key=f"suggestion-{i}-{cidx}", use_container_width=True):
                                    process_text_input(opt)
                        st.markdown("</div>", unsafe_allow_html=True)
                    # Food grid below suggestions
                    if "food_items" in chat:
                        display_food_grid(chat["food_items"], i)

    user_input = st.chat_input("Type your food order here... (e.g., 'pizza under 300 rupees')")
    if user_input:
        process_text_input(user_input)


# ======= Cart and Wishlist Pages =======
def show_cart_page():
    if st.session_state.cart_items:
        st.markdown("## 🛒 Cart")
        for idx, item in enumerate(st.session_state.cart_items):
            st.write(f"{item['name']} x {item.get('quantity', 1)}")
        total_amount = sum(item['quantity'] * item.get('price', 0) for item in st.session_state.cart_items)
        st.write(f"**Total: ₹{total_amount}**")
        if st.button("Place Order"):
            place_order(total_amount)
    else:
        st.info("Your cart is empty.")

def show_wishlist_page():
    if st.session_state.wishlist_items:
        st.markdown("""
        <div style="font-size:1.5rem;margin-bottom:10px;">💖 <b>Wishlist</b></div>
        """, unsafe_allow_html=True)
        for item in st.session_state.wishlist_items:
            colA, colB = st.columns([4,1])
            with colA:
                st.markdown(
                    f"<div style='padding:14px 0;font-size:1.16rem;'>{item['name']}</div>",
                    unsafe_allow_html=True)
            with colB:
                if st.button("🛒 Add to Cart", key=f"wl-add-{item['id']}", use_container_width=True):
                    add_to_cart(item)
                    st.success(f"{item['name']} added to cart!")
    else:
        st.info("Your wishlist is empty.")


# ======= Display Food Grid (Enhanced Card Layout) =======
def display_food_grid(food_items, chat_index):
    cols = st.columns(len(food_items))
    for idx, item in enumerate(food_items):
        # Rating: use from data or default to 4.3
        rating = item.get('rating', None)
        if rating is None:
            rating = round(4.2 + 0.3 * ((idx+1)%2), 1)  # 4.2, 4.5 alternating
        # Delivery time
        time = item.get('delivery_time', None)
        # Veg/non-veg icon
        veg_icon = ""
        if item.get('vegetarian', None) is not None:
            veg_icon = "🥗" if item['vegetarian'] else "🍗"

        with cols[idx]:
            st.markdown(f"""<div class="food-card">
                <h4>{veg_icon} {item['name']}</h4>
                <div style="margin-bottom:3px;"><b>₹{item['price']}</b></div>
                <div style="font-size:0.98rem;color:#888;">{item['description']}</div>
                <div style="margin-top:8px;">
                    <span style="background:#ffe082;padding:3px 12px;border-radius:6px;">
                        ⭐ {rating}
                    </span>
                    {'<span style="margin-left:9px;background:#c5e1a5;padding:3px 12px;border-radius:6px;">'+str(time)+' min</span>' if time else ''}
                </div>
                <br>
                """, unsafe_allow_html=True)
            if st.button("Add to Cart", key=f"add-{chat_index}-{idx}"):
                add_to_cart(item)
            wishlist_label = (
                "Remove from Wishlist"
                if any(w['id'] == item['id'] for w in st.session_state.wishlist_items)
                else "Add to Wishlist"
            )
            if st.button(wishlist_label, key=f"wish-{chat_index}-{idx}"):
                toggle_wishlist(item)
            st.markdown("</div>", unsafe_allow_html=True)


# ======= Cart & Wishlist Logic =======
def toggle_wishlist(item):
    existing_item = next((w for w in st.session_state.wishlist_items if w['id'] == item['id']), None)
    if existing_item:
        st.session_state.wishlist_items = [w for w in st.session_state.wishlist_items if w['id'] != item['id']]
    else:
        st.session_state.wishlist_items.append(item.copy())

def add_to_cart(item):
    existing_item = next((c for c in st.session_state.cart_items if c['id'] == item['id']), None)
    if existing_item:
        existing_item['quantity'] = existing_item.get('quantity', 1) + 1
    else:
        item_copy = item.copy()
        item_copy['quantity'] = 1
        st.session_state.cart_items.append(item_copy)

def place_order(total_amount):
    st.success(f"🎉 Order placed successfully! Total: ₹{total_amount}")
    st.balloons()
    st.session_state.cart_items = []
    st.markdown("""
    <div style="background: linear-gradient(135deg, #28a745, #20c997); color: white; padding: 30px; border-radius: 15px; text-align: center; margin: 20px 0;">
        <h2>🎉 Order Confirmed!</h2>
        <p style="font-size: 1.2rem; margin: 15px 0;">Your delicious meal is being prepared!</p>
        <p style="font-size: 1rem; opacity: 0.9;">📱 Confirmation sent to your phone<br>🚚 Estimated delivery: 30-45 minutes</p>
    </div>
    """, unsafe_allow_html=True)

# ======= Backend Connection Check =======
def test_backend_connection():
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=3)
        return response.status_code == 200
    except:
        return False

# ======= Process Voice Input - Sends audio to backend =======
def process_voice_input(audio_bytes):
    with st.spinner("🎤 Converting speech to text..."):
        try:
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_file.flush()
                with open(temp_file.name, 'rb') as audio_file:
                    files = {'audio_file': (temp_file.name, audio_file, 'audio/wav')}
                    response = requests.post(f"{API_BASE_URL}/speech-to-text", files=files, timeout=30)
                if response.status_code == 200:
                    result = response.json()
                    if result.get('success', False):
                        recognized_text = result['text']
                        st.success(f"🎯 Recognized: **{recognized_text}**")
                        st.session_state.chat_history.append({
                            "role": "user",
                            "content": recognized_text,
                            "method": "voice"
                        })
                        process_chat_message(recognized_text)
                    else:
                        st.error(f"❌ Speech recognition failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            st.error(f"❌ Voice processing error: {str(e)}")
        finally:
            try:
                import os
                if 'temp_file' in locals() and os.path.exists(temp_file.name):
                    os.unlink(temp_file.name)
            except:
                pass

# ======= Process Text Input =======
def process_text_input(user_input):
    st.session_state.chat_history.append({
        "role": "user",
        "content": user_input,
        "method": "text"
    })
    process_chat_message(user_input)

def process_quick_query(query):
    st.session_state.chat_history.append({
        "role": "user",
        "content": query,
        "method": "quick"
    })
    process_chat_message(query)
    st.rerun()

# ======= Chat Processing (Enhanced) =======
def process_chat_message(message):
    try:
        with st.spinner("🤖 AI is thinking..."):
            response = requests.post(
                f"{API_BASE_URL}/chat",
                json={"message": message},
                timeout=15
            )
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                ai_response = result["response"]
                chat_type = ai_response.get("type", "general")
                # Add more context, emoji and suggestions
                if chat_type == "food_search":
                    emoji = "🍕🍔🍛🥗🥢"
                    main_message = f"{emoji} {ai_response['message']}"
                    suggestion_text = "Would you like to:"
                    suggest = ai_response.get("suggestions", [])
                else:
                    emoji = "🤖"
                    main_message = f"{emoji} {ai_response['message']}"
                    suggestion_text = "Try one of these:"
                    suggest = ai_response.get("suggestions", [])
                chat_data = {
                    "role": "assistant",
                    "content": main_message,
                    "type": chat_type
                }
                if "food_items" in ai_response:
                    chat_data["food_items"] = ai_response["food_items"]
                if suggest:
                    chat_data["suggestions"] = suggest
                st.session_state.chat_history.append(chat_data)
                # Make suggestions interactive at the next render (show_home_page)
                st.rerun()
            else:
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": "🤖❌ Sorry, I couldn't process that request. Please try refining your query."
                })
                st.rerun()
        else:
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": "🤖❌ Sorry, the backend did not respond."
            })
            st.rerun()
    except Exception as e:
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": f"🤖❌ Error: {str(e)}"
        })
        st.rerun()


# ======= Entry Point =======
if __name__ == "__main__":
    main()
