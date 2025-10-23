# app/services/food_api_service.py
import requests
import json
from typing import Dict, List, Optional
from app.config import settings
import asyncio
import aiohttp

class RealFoodAPIService:
    def __init__(self):
        self.rapidapi_key = settings.RAPIDAPI_KEY
        self.spoonacular_key = settings.SPOONACULAR_API_KEY
        
        # API endpoints
        self.apis = {
            'worldwide_restaurants': {
                'url': 'https://worldwide-restaurants.p.rapidapi.com',
                'headers': {
                    'X-RapidAPI-Key': self.rapidapi_key,
                    'X-RapidAPI-Host': 'worldwide-restaurants.p.rapidapi.com'
                }
            },
            'documenu': {
                'url': 'https://documenu.p.rapidapi.com',
                'headers': {
                    'X-RapidAPI-Key': self.rapidapi_key,
                    'X-RapidAPI-Host': 'documenu.p.rapidapi.com'
                }
            },
            'spoonacular': {
                'url': 'https://api.spoonacular.com',
                'params': {'apiKey': self.spoonacular_key}
            },
            'edamam': {
                'url': 'https://edamam-food-and-grocery-database.p.rapidapi.com',
                'headers': {
                    'X-RapidAPI-Key': self.rapidapi_key,
                    'X-RapidAPI-Host': 'edamam-food-and-grocery-database.p.rapidapi.com'
                }
            }
        }
    
    async def search_restaurants(self, location: str = "New York", cuisine: str = None) -> List[Dict]:
        """Search restaurants using Worldwide Restaurants API"""
        try:
            url = f"{self.apis['worldwide_restaurants']['url']}/search"
            params = {
                'location': location,
                'limit': 20
            }
            if cuisine:
                params['cuisine'] = cuisine
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url, 
                    headers=self.apis['worldwide_restaurants']['headers'],
                    params=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._format_restaurant_data(data.get('restaurants', []))
                    else:
                        # Fallback to mock data
                        return self._get_mock_restaurants()
        except Exception as e:
            print(f"API Error: {e}")
            return self._get_mock_restaurants()
    
    async def get_menu_items(self, restaurant_name: str, location: str = "New York") -> List[Dict]:
        """Get menu items using Documenu API"""
        try:
            url = f"{self.apis['documenu']['url']}/menuitems/search"
            params = {
                'restaurant_name': restaurant_name,
                'location': location
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    url,
                    headers=self.apis['documenu']['headers'],
                    params=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._format_menu_data(data.get('data', []))
                    else:
                        return self._get_mock_menu_items(restaurant_name)
        except Exception as e:
            print(f"Menu API Error: {e}")
            return self._get_mock_menu_items(restaurant_name)
    
    async def search_recipes(self, query: str, number: int = 10) -> List[Dict]:
        """Search recipes using Spoonacular API"""
        try:
            url = f"{self.apis['spoonacular']['url']}/recipes/complexSearch"
            params = {
                'query': query,
                'number': number,
                'addRecipeInformation': True,
                'apiKey': self.spoonacular_key
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        return self._format_recipe_data(data.get('results', []))
                    else:
                        return []
        except Exception as e:
            print(f"Recipe API Error: {e}")
            return []
    
    def _format_restaurant_data(self, restaurants: List[Dict]) -> List[Dict]:
        """Format restaurant data to standard format"""
        formatted = []
        for restaurant in restaurants:
            formatted.append({
                'id': restaurant.get('id', f"rest_{len(formatted)}"),
                'name': restaurant.get('name', 'Unknown Restaurant'),
                'cuisine': restaurant.get('cuisine', 'General'),
                'rating': restaurant.get('rating', 4.0),
                'delivery_time': restaurant.get('delivery_time', 30),
                'delivery_fee': restaurant.get('delivery_fee', 2.99),
                'address': restaurant.get('address', ''),
                'phone': restaurant.get('phone', ''),
                'price_range': restaurant.get('price_range', '$$')
            })
        return formatted
    
    def _format_menu_data(self, menu_items: List[Dict]) -> List[Dict]:
        """Format menu data to standard format"""
        formatted = []
        for item in menu_items:
            formatted.append({
                'id': item.get('id', f"item_{len(formatted)}"),
                'name': item.get('menu_item_name', 'Unknown Item'),
                'description': item.get('menu_item_description', ''),
                'price': float(item.get('price', '0').replace('$', '')) if item.get('price') else 12.99,
                'category': item.get('section_name', 'Main'),
                'restaurant_id': item.get('restaurant_id', ''),
                'is_available': True
            })
        return formatted
    
    def _format_recipe_data(self, recipes: List[Dict]) -> List[Dict]:
        """Format recipe data for restaurant-style menu items"""
        formatted = []
        for recipe in recipes:
            formatted.append({
                'id': f"recipe_{recipe.get('id', len(formatted))}",
                'name': recipe.get('title', 'Unknown Dish'),
                'description': recipe.get('summary', '').replace('<b>', '').replace('</b>', '')[:200],
                'price': round(recipe.get('pricePerServing', 1200) / 100, 2),  # Convert cents to dollars
                'category': 'Recipe-based',
                'prep_time': recipe.get('readyInMinutes', 30),
                'servings': recipe.get('servings', 2),
                'is_available': True,
                'image': recipe.get('image', '')
            })
        return formatted
    
    def _get_mock_restaurants(self) -> List[Dict]:
        """Fallback mock restaurant data"""
        return [
            {
                'id': 'rest_001',
                'name': "Domino's Pizza",
                'cuisine': 'Italian',
                'rating': 4.2,
                'delivery_time': 25,
                'delivery_fee': 3.99,
                'address': '123 Main St',
                'phone': '555-0123',
                'price_range': '$$'
            },
            {
                'id': 'rest_002',
                'name': "Pizza Hut",
                'cuisine': 'Italian', 
                'rating': 4.0,
                'delivery_time': 30,
                'delivery_fee': 2.99,
                'address': '456 Oak Ave',
                'phone': '555-0124',
                'price_range': '$$'
            },
            {
                'id': 'rest_003',
                'name': "Biryani House",
                'cuisine': 'Indian',
                'rating': 4.5,
                'delivery_time': 35,
                'delivery_fee': 4.99,
                'address': '789 Spice Rd',
                'phone': '555-0125',
                'price_range': '$$$'
            }
        ]
    
    def _get_mock_menu_items(self, restaurant_name: str) -> List[Dict]:
        """Fallback mock menu items"""
        if "domino" in restaurant_name.lower():
            return [
                {'id': 'item_001', 'name': 'Margherita Pizza', 'description': 'Classic cheese pizza', 'price': 12.99, 'category': 'Pizza', 'is_available': True},
                {'id': 'item_002', 'name': 'Pepperoni Pizza', 'description': 'Pizza with pepperoni', 'price': 15.99, 'category': 'Pizza', 'is_available': True}
            ]
        elif "biryani" in restaurant_name.lower():
            return [
                {'id': 'item_006', 'name': 'Chicken Biryani', 'description': 'Aromatic chicken biryani', 'price': 16.99, 'category': 'Main Course', 'is_available': True},
                {'id': 'item_007', 'name': 'Paneer Biryani', 'description': 'Vegetarian biryani', 'price': 14.99, 'category': 'Main Course', 'is_available': True}
            ]
        else:
            return [
                {'id': 'item_generic', 'name': 'Chef Special', 'description': 'House specialty', 'price': 18.99, 'category': 'Special', 'is_available': True}
            ]

# Initialize service
food_api_service = RealFoodAPIService()
