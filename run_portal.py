import streamlit as st
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv
from spotify_analytics import SpotifyAnalytics
from personal_dashboard import render_personal
from business_dashboard import render_business

load_dotenv()
engine = create_engine(f"mssql+pymssql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}?charset=utf8")
az = SpotifyAnalytics(engine)

nav = st.sidebar.radio("導覽菜單", ["👤 Spotify 個人分析", "💰 Spotify 商業分析"])

if nav == "👤 Spotify 個人分析":
    render_personal(az)
else:
    render_business(az)