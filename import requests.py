import requests
import tkinter as tk
from datetime import datetime
from urllib.request import urlopen
import io
from PIL import Image, ImageTk, ImageOps, ImageFilter, ImageDraw

API_KEY = "750b9e1abc4499a3860e231b2d5b10d5"
BASE_URL = "https://api.openweathermap.org/data/2.5/weather"
AQI_URL = "http://api.openweathermap.org/data/2.5/air_pollution"
ICON_URL = "http://openweathermap.org/img/wn/{}.png"
FAV_CITIES = ["New York", "London", "Tokyo", "New Delhi", "Mumbai"]

# --------- COLORS (simple & high contrast) ---------
# Dark mode
MAIN_BG = "#111111"
CARD_BG = "#1e1e1e"
ENTRY_BG = "#101010"
BTN_BG = "#395BDB"
BTN_FG = "#ffffff"
RESULT_BG = "#000000"
RESULT_TEXT = "#ffffff"
ERROR_COLOR = "#ff4b6a"
FAV_BG = "#151515"
FAV_FG = "#9bb5ff"
FOOTER_FG = "#9ca3af"
CLOCK_FG = "#4fd1ff"

# Light mode
LIGHT_MAIN = "#f3f4f6"
LIGHT_CARD = "#ffffff"
LIGHT_ENTRY = "#ffffff"
LIGHT_BTN = "#395BDB"
LIGHT_RESULT = "#ffffff"
LIGHT_TEXT = "#111827"
LIGHT_FAV_BG = "#e5e7ff"
LIGHT_FAV_FG = "#1d3f9f"
LIGHT_FOOTER = "#4b5563"
LIGHT_CLOCK = "#2563eb"

# --------- FONTS (Times for headings, Segoe for data) ---------
FONT_TITLE = ("Times New Roman", 30, "bold")
FONT_SUBTITLE = ("Times New Roman", 14)
FONT_HEADING = ("Times New Roman", 20, "bold")
FONT_LABEL = ("Times New Roman", 12)
FONT_MAIN = ("Segoe UI", 12)
FONT_RESULT = ("Consolas", 12)
FONT_CLOCK = ("Times New Roman", 14, "bold")
FONT_BUTTON = ("Segoe UI", 12, "bold")

icon_image = None
is_dark_mode = True

# --------- ROOT & FRAMES ---------
window = tk.Tk()
window.title("SkyWhisper")
window.geometry("620x600")
window.resizable(False, False)

start_frame = tk.Frame(window)
app_frame = tk.Frame(window)


def get_colors():
    if is_dark_mode:
        return dict(
            main=MAIN_BG, card=CARD_BG, entry=ENTRY_BG,
            btn=BTN_BG, btn_fg=BTN_FG,
            result=RESULT_BG, text=RESULT_TEXT,
            error=ERROR_COLOR,
            fav_bg=FAV_BG, fav_fg=FAV_FG,
            footer=FOOTER_FG, clock=CLOCK_FG,
        )
    else:
        return dict(
            main=LIGHT_MAIN, card=LIGHT_CARD, entry=LIGHT_ENTRY,
            btn=LIGHT_BTN, btn_fg=BTN_FG,
            result=LIGHT_RESULT, text=LIGHT_TEXT,
            error=ERROR_COLOR,
            fav_bg=LIGHT_FAV_BG, fav_fg=LIGHT_FAV_FG,
            footer=LIGHT_FOOTER, clock=LIGHT_CLOCK,
        )


def apply_theme():
    c = get_colors()
    window.configure(bg=c["main"])
    start_frame.configure(bg=c["main"])
    app_frame.configure(bg=c["main"])

    # Start screen
    start_card.configure(bg=c["card"])
    start_title.configure(bg=c["card"], fg="#395BDB")
    start_subtitle.configure(bg=c["card"], fg=c["text"])
    start_btn.configure(
        bg=c["btn"], fg=c["btn_fg"],
        activebackground="#2239a5", activeforeground=c["btn_fg"]
    )

    # App screen
    clock_label.configure(bg=c["main"], fg=c["clock"])
    header_frame.configure(bg=c["main"])
    header.configure(bg=c["main"], fg="#395BDB")

    top_card.configure(bg=c["card"])
    top_frame.configure(bg=c["card"])
    label_city.configure(bg=c["card"], fg=c["text"])
    city_entry.configure(
        bg=c["entry"],
        fg=c["text"],
        insertbackground=c["text"],
        bd=1,
        highlightthickness=0
    )
    search_btn.configure(
        bg=c["btn"], fg=c["btn_fg"],
        activebackground="#2239a5", activeforeground=c["btn_fg"]
    )

    fav_card.configure(bg=c["card"])
    fav_frame.configure(bg=c["card"])
    fav_label.configure(bg=c["card"], fg=c["text"])
    for widget in fav_frame.winfo_children():
        if isinstance(widget, tk.Button):
            widget.configure(
                bg=c["fav_bg"], fg=c["fav_fg"],
                activebackground=c["fav_bg"], activeforeground=c["fav_fg"]
            )

    weather_card.configure(bg=c["card"])
    weather_frame.configure(bg=c["card"])
    icon_canvas.configure(bg=c["card"])

    # For now keep result box always clearly visible
    result_label.configure(bg="white", fg="black")

    footer.configure(bg=c["main"], fg=c["footer"])

    theme_btn.configure(
        bg=c["fav_bg"],
        fg=c["fav_fg"],
        activebackground=c["fav_bg"],
        activeforeground=c["fav_fg"],
        text="🌞 Light" if is_dark_mode else "🌙 Dark"
    )


def toggle_theme():
    global is_dark_mode
    is_dark_mode = not is_dark_mode
    apply_theme()


def update_clock():
    now = datetime.now().strftime('%A %b %d, %Y  %H:%M:%S')
    clock_label.config(text=now)
    window.after(1000, update_clock)


def get_aqi(lat, lon):
    if lat is None or lon is None:
        return "AQI         : Unavailable"
    params = {"lat": lat, "lon": lon, "appid": API_KEY}
    try:
        resp = requests.get(AQI_URL, params=params, timeout=6)
        data = resp.json()
        lst = data.get("list")
        if not lst:
            return "AQI         : Unavailable"
        aqi = lst[0].get("main", {}).get("aqi")
        if aqi is None:
            return "AQI         : Unavailable"
        scale = {
            1: "Good 🟢",
            2: "Fair 🟡",
            3: "Moderate 🟠",
            4: "Poor 🔴",
            5: "Very Poor 🟤",
        }  # AQI mapping 1–5 from OpenWeather docs.[web:35][web:36]
        return f"AQI         : {aqi} ({scale.get(aqi, 'Unknown')})"
    except Exception:
        return "AQI         : Unavailable"


def get_weather(city=None):
    city = city or city_entry.get().strip()
    if not city:
        update_result("Please enter a city name.", error=True)
        icon_canvas.delete("all")
        return

    params = {"q": city, "appid": API_KEY, "units": "metric"}
    try:
        resp = requests.get(BASE_URL, params=params, timeout=6)
        data = resp.json()
        print("RAW WEATHER RESPONSE:", data)  # DEBUG
    except Exception as e:
        print("NETWORK ERROR:", e)            # DEBUG
        update_result("Network error! Check your connection or try again.", error=True)
        icon_canvas.delete("all")
        return

    if data.get("cod") != 200:
        update_result(f"Error: {data.get('message', 'Unknown error')}", error=True)
        icon_canvas.delete("all")
        return

    name = data.get("name", "-")
    country = data.get("sys", {}).get("country", "-")
    weather = data.get("weather", [{}])[0]
    desc = weather.get("description", "-").title()
    main = data.get("main", {})
    temp = main.get("temp", "-")
    feels_like = main.get("feels_like", "-")
    temp_min = main.get("temp_min", "-")
    temp_max = main.get("temp_max", "-")
    humidity = main.get("humidity", "-")
    pressure = main.get("pressure", "-")
    wind = data.get("wind", {})
    wind_speed = wind.get("speed", "-")
    wind_deg = wind.get("deg", "-")
    clouds = data.get("clouds", {}).get("all", "-")
    visibility = data.get("visibility", "-")

    # timezone offset (seconds from UTC).[web:165]
    tz_offset = data.get("timezone", 0)
    utc_now = datetime.utcnow().timestamp()
    local_time = datetime.fromtimestamp(utc_now + tz_offset).strftime("%H:%M:%S")
    sunrise = datetime.fromtimestamp(
        data["sys"]["sunrise"] + tz_offset
    ).strftime("%H:%M:%S")
    sunset = datetime.fromtimestamp(
        data["sys"]["sunset"] + tz_offset
    ).strftime("%H:%M:%S")

    coord = data.get("coord", {})
    lat = coord.get("lat")
    lon = coord.get("lon")
    aqi_line = get_aqi(lat, lon)

    text = f"""
SkyWhisper · {name}, {country}
Local Time  : {local_time}
------------------------------
{desc}
Temperature : {temp}°C (Feels like {feels_like}°C)
Min/Max     : {temp_min}°C / {temp_max}°C
{aqi_line}
Humidity    : {humidity}%
Pressure    : {pressure} hPa
Wind        : {wind_speed} m/s, {wind_deg}°
Cloudiness  : {clouds}%
Visibility  : {visibility} meters
Sunrise     : {sunrise} Local
Sunset      : {sunset} Local
""".strip()

    update_result(text)
    update_icon(weather.get("icon"))


def update_result(text, error=False):
    print("UPDATE_RESULT CALLED WITH:\n", text)  # DEBUG
    # For now keep debug colors and editable so you can see everything
    result_label.config(
        state="normal",
        bg="white",
        fg="red" if error else "black"
    )
    result_label.delete("1.0", tk.END)
    result_label.insert(tk.END, text)
    # When you are happy, you can re-disable:
    # result_label.config(state="disabled")


def update_icon(icon_code):
    global icon_image
    icon_canvas.delete("all")
    if not icon_code:
        return
    try:
        url = ICON_URL.format(icon_code)
        with urlopen(url) as u:
            raw = u.read()

        img = Image.open(io.BytesIO(raw)).convert("RGBA")
        img = img.resize((80, 80), Image.LANCZOS)

        mask = Image.new("L", (80, 80), 0)
        mdraw = ImageDraw.Draw(mask)
        mdraw.ellipse((4, 4, 76, 76), fill=255)

        circle = ImageOps.fit(img, (80, 80), centering=(0.5, 0.5))
        circle.putalpha(mask)

        bg = Image.new("RGBA", (90, 90), (0, 0, 0, 0))
        glow = Image.new("RGBA", (90, 90), (57, 91, 219, 60))
        gmask = Image.new("L", (90, 90), 0)
        gdraw = ImageDraw.Draw(gmask)
        gdraw.ellipse((0, 0, 90, 90), fill=255)
        glow.putalpha(gmask)
        glow = glow.filter(ImageFilter.GaussianBlur(5))
        bg.paste(glow, (0, 0), glow)
        bg.paste(circle, (5, 5), circle)

        icon_image = ImageTk.PhotoImage(bg)
        cx = int(icon_canvas["width"]) // 2
        cy = int(icon_canvas["height"]) // 2
        icon_canvas.create_image(cx, cy, image=icon_image)
    except Exception as e:
        print("ICON ERROR:", e)


def select_favorite(city):
    city_entry.delete(0, tk.END)
    city_entry.insert(0, city)
    get_weather(city)


def show_start():
    app_frame.pack_forget()
    start_frame.pack(fill="both", expand=True)


def show_app():
    start_frame.pack_forget()
    app_frame.pack(fill="both", expand=True)


# --------- START SCREEN ---------
start_frame.pack(fill="both", expand=True)
c0 = get_colors()

start_card = tk.Frame(start_frame, bg=c0["card"])
start_card.place(relx=0.5, rely=0.5, anchor="center", width=430, height=260)

start_title = tk.Label(
    start_card,
    text="SkyWhisper",
    font=FONT_TITLE,
    bg=c0["card"],
    fg="#395BDB",
)
start_title.pack(pady=(22, 4))

start_subtitle = tk.Label(
    start_card,
    text="Clean weather, AQI and dark / light mode.",
    font=FONT_SUBTITLE,
    bg=c0["card"],
    fg=c0["text"],
)
start_subtitle.pack(pady=(0, 20))

start_btn = tk.Button(
    start_card,
    text="Launch App",
    font=FONT_BUTTON,
    bg=c0["btn"],
    fg=c0["btn_fg"],
    bd=0,
    padx=22,
    pady=10,
    cursor="hand2",
    activebackground="#2239a5",
    activeforeground=c0["btn_fg"],
    command=show_app,
)
start_btn.pack(pady=(0, 10))

# --------- APP SCREEN ---------
clock_label = tk.Label(app_frame, font=FONT_CLOCK, bg=c0["main"], fg=c0["clock"])
clock_label.pack(pady=(16, 0))
update_clock()

header_frame = tk.Frame(app_frame, bg=c0["main"])
header_frame.pack(pady=4, fill="x", padx=18)

header = tk.Label(
    header_frame,
    text="SkyWhisper Weather",
    font=FONT_HEADING,
    bg=c0["main"],
    fg="#395BDB",
)
header.pack(side="left")

theme_btn = tk.Button(
    header_frame,
    text="🌞 Light",
    font=FONT_BUTTON,
    bg=c0["fav_bg"],
    fg=c0["fav_fg"],
    bd=0,
    padx=10,
    pady=4,
    cursor="hand2",
    command=toggle_theme,
)
theme_btn.pack(side="right")

top_card = tk.Frame(app_frame, bg=c0["card"])
top_card.pack(pady=(8, 0), fill="x", padx=18)

top_frame = tk.Frame(top_card, bg=c0["card"])
top_frame.pack(pady=10, padx=10)

label_city = tk.Label(
    top_frame,
    text="City",
    font=FONT_LABEL,
    bg=c0["card"],
    fg=c0["text"],
)
label_city.pack(side="left", padx=(0, 8))

city_entry = tk.Entry(
    top_frame,
    font=FONT_MAIN,
    width=22,
    bg=c0["entry"],
    fg=c0["text"],
    insertbackground=c0["text"],
)
city_entry.pack(side="left", padx=(0, 10))

search_btn = tk.Button(
    top_frame,
    text="Get Weather",
    command=get_weather,
    font=FONT_BUTTON,
    bg=c0["btn"],
    fg=c0["btn_fg"],
    width=13,
    bd=0,
    activebackground="#2239a5",
    activeforeground=c0["btn_fg"],
    cursor="hand2",
)
search_btn.pack(side="left")

fav_card = tk.Frame(app_frame, bg=c0["card"])
fav_card.pack(pady=(8, 0), fill="x", padx=18)

fav_frame = tk.Frame(fav_card, bg=c0["card"])
fav_frame.pack(pady=8, padx=10)

fav_label = tk.Label(
    fav_frame,
    text="Favorites:",
    font=FONT_LABEL,
    bg=c0["card"],
    fg=c0["text"],
)
fav_label.pack(side="left", padx=(0, 6))

for city in FAV_CITIES:
    btn = tk.Button(
        fav_frame,
        text=city,
        font=("Segoe UI", 10),
        bg=c0["fav_bg"],
        fg=c0["fav_fg"],
        bd=0,
        padx=10,
        pady=3,
        cursor="hand2",
        activebackground=c0["fav_bg"],
        activeforeground=c0["fav_fg"],
        command=lambda c=city: select_favorite(c),
    )
    btn.pack(side="left", padx=2)

weather_card = tk.Frame(app_frame, bg=c0["card"])
weather_card.pack(pady=10, fill="both", expand=True, padx=18)

weather_frame = tk.Frame(weather_card, bg=c0["card"])
weather_frame.pack(fill="both", expand=True, padx=10, pady=10)

icon_canvas = tk.Canvas(
    weather_frame,
    width=90,
    height=90,
    bg=c0["card"],
    bd=0,
    highlightthickness=0,
)
icon_canvas.pack(side="right", padx=10, pady=(10, 0))

result_label = tk.Text(
    weather_frame,
    font=("Segoe UI", 12),
    height=20,
    width=58,
    state="normal",      # debug: editable
    bg="white",
    fg="black",
    bd=1,
    wrap="word",
)
result_label.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=(2, 2))

footer = tk.Label(
    app_frame,
    text="powered by OpenWeather.org",
    font=("Times New Roman", 11),
    bg=c0["main"],
    fg=c0["footer"],
    pady=10,
)
footer.pack(side="bottom")

apply_theme()
window.mainloop()
