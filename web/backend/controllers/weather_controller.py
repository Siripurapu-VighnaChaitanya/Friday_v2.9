import os
import requests
from urllib.parse import quote
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def get_weather(location: str) -> str:
    """
    Fetches the current weather for a specific location using WeatherAPI.com.
    """
    api_key = os.getenv("WEATHER_API_KEY")
    if not api_key:
        return "Weather API Key is not configured on this server, sir."

    if not location or not location.strip():
        return "Please specify a city name to check the weather, sir."

    url = f"https://api.weatherapi.com/v1/current.json?key={api_key}&q={quote(location.strip())}"

    try:
        response = requests.get(url, timeout=6)
        if response.status_code == 200:
            data = response.json()
            city = data['location']['name']
            country = data['location'].get('country', '')
            temp_c = data['current']['temp_c']
            humidity = data['current'].get('humidity')
            condition = data['current']['condition']['text'].lower()
            loc_str = f"{city}, {country}" if country else city
            hum_str = f" with {humidity}% humidity" if humidity is not None else ""
            return f"The current weather in {loc_str} is {temp_c} degrees Celsius, {condition}{hum_str}, sir."
        elif response.status_code == 400:
            return f"I couldn't find weather data for {location}. Please check the city name, sir."
        else:
            return "The weather service is temporarily unavailable, sir."
    except Exception as e:
        print(f"Weather API Error: {e}")
        return "There was an error communicating with the weather service, sir."
