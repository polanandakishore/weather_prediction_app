from flask import Flask, request, jsonify, render_template_string
import requests
from collections import defaultdict

app = Flask(__name__)

# 🔑 Replace with your OpenWeatherMap API key
API_KEY = "f179ffd3cdd719507d5b8a69b60d735d"

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Weather App</title>
  <style>
    body {
      font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
      background: linear-gradient(135deg, #667eea, #764ba2);
      color: #fff;
      text-align: center;
      padding: 50px;
      margin: 0;
      min-height: 100vh;
      display: flex;
      justify-content: center;
      align-items: center;
    }
    .container {
      background: rgba(255, 255, 255, 0.1);
      padding: 30px 40px;
      border-radius: 20px;
      backdrop-filter: blur(12px);
      box-shadow: 0 8px 25px rgba(0,0,0,0.3);
      width: 90%;
      max-width: 600px;
      transition: transform 0.3s ease;
    }
    .container:hover {
      transform: scale(1.02);
    }
    h1 {
      margin-bottom: 20px;
      font-size: 2.2rem;
      text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    input {
      padding: 12px 15px;
      border-radius: 10px;
      border: none;
      width: 70%;
      outline: none;
      font-size: 16px;
    }
    button {
      padding: 12px 18px;
      border: none;
      border-radius: 10px;
      margin-left: 10px;
      background: linear-gradient(45deg, #ff9800, #ff5722);
      color: white;
      cursor: pointer;
      font-weight: bold;
      font-size: 15px;
      transition: all 0.3s ease;
    }
    button:hover {
      background: linear-gradient(45deg, #ff5722, #ff9800);
      transform: scale(1.05);
    }
    #result {
      margin-top: 25px;
      font-size: 18px;
      line-height: 1.6;
    }
    #result img {
      width: 80px;
      height: 80px;
    }
    .forecast {
      margin-top: 30px;
      display: flex;
      gap: 15px;
      flex-wrap: wrap;
      justify-content: center;
    }
    .forecast-item {
      background: rgba(255,255,255,0.15);
      padding: 15px;
      border-radius: 12px;
      min-width: 130px;
      box-shadow: 0 4px 15px rgba(0,0,0,0.2);
      transition: transform 0.3s ease;
    }
    .forecast-item:hover {
      transform: translateY(-5px);
      background: rgba(255,255,255,0.25);
    }
    .forecast-item h4 {
      margin-bottom: 8px;
      font-size: 16px;
      color: #ffe082;
    }
    .forecast-item img {
      width: 60px;
      height: 60px;
    }
    .forecast-item p {
      margin: 4px 0;
      font-size: 14px;
    }
  </style>
</head>
<body>
  <div class="container">
    <h1>🌦 Weather Prediction App</h1>
    <input type="text" id="cityInput" placeholder="Enter city name">
    <button onclick="getWeather()">Get Weather</button>
    <div id="result"></div>
    <div id="forecast" class="forecast"></div>
  </div>

  <script>
    async function getWeather() {
      const city = document.getElementById("cityInput").value;
      const resultDiv = document.getElementById("result");
      const forecastDiv = document.getElementById("forecast");

      if (!city) {
        resultDiv.innerHTML = "⚠ Please enter a city name.";
        forecastDiv.innerHTML = "";
        return;
      }

      try {
        const res = await fetch("/weather", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ city })
        });

        const data = await res.json();

        if (res.ok) {
          resultDiv.innerHTML = `
            <h2>${data.current.city}, ${data.current.country}</h2>
            <img src="https://openweathermap.org/img/wn/${data.current.icon}@2x.png" alt="Weather Icon">
            <p>🌡 Temperature: <b>${data.current.temperature} °C</b></p>
            <p>☁ Weather: <b>${data.current.description}</b></p>
            <p>💧 Humidity: ${data.current.humidity}%</p>
            <p>💨 Wind Speed: ${data.current.wind} m/s</p>
          `;

          forecastDiv.innerHTML = "";
          data.forecast.forEach(day => {
            const item = document.createElement("div");
            item.className = "forecast-item";
            item.innerHTML = `
              <h4>${day.date}</h4>
              <img src="https://openweathermap.org/img/wn/${day.icon}@2x.png" alt="Weather Icon">
              <p>${day.description}</p>
              <p>🌡 ${day.avg_temp} °C</p>
            `;
            forecastDiv.appendChild(item);
          });

        } else {
          resultDiv.innerHTML = `❌ ${data.error}`;
          forecastDiv.innerHTML = "";
        }
      } catch (err) {
        resultDiv.innerHTML = "⚠ Error fetching weather data.";
        forecastDiv.innerHTML = "";
        console.error(err);
      }
    }
  </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_PAGE)

@app.route('/weather', methods=['POST'])
def weather():
    city = request.json.get("city")
    if not city:
        return jsonify({"error": "City is required"}), 400

    # --- Current weather ---
    current_url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    r1 = requests.get(current_url)
    if r1.status_code != 200:
        return jsonify({"error": "City not found"}), 404
    current = r1.json()
    current_data = {
        "city": current["name"],
        "country": current["sys"]["country"],
        "temperature": current["main"]["temp"],
        "description": current["weather"][0]["description"],
        "humidity": current["main"]["humidity"],
        "wind": current["wind"]["speed"],
        "icon": current["weather"][0]["icon"]
    }

    # --- Forecast (5 days / 3 hours) ---
    forecast_url = f"https://api.openweathermap.org/data/2.5/forecast?q={city}&appid={API_KEY}&units=metric"
    r2 = requests.get(forecast_url)
    forecast = r2.json()

    daily = defaultdict(list)
    descs = defaultdict(list)
    icons = defaultdict(list)

    for item in forecast.get("list", []):
        date = item["dt_txt"].split(" ")[0]  # take only date part
        daily[date].append(item["main"]["temp"])
        descs[date].append(item["weather"][0]["description"])
        icons[date].append(item["weather"][0]["icon"])

    forecast_list = []
    for date, temps in list(daily.items())[:5]:
        avg_temp = round(sum(temps)/len(temps), 1)
        common_desc = max(set(descs[date]), key=descs[date].count)
        common_icon = max(set(icons[date]), key=icons[date].count)
        forecast_list.append({
            "date": date,
            "avg_temp": avg_temp,
            "description": common_desc,
            "icon": common_icon
        })

    return jsonify({"current": current_data, "forecast": forecast_list})

if __name__ == "__main__":
    app.run(debug=True)
