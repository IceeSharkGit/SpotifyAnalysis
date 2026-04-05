"""
🚀 spotify_etl.py | 職責：雙引擎數據補全與 T-SQL 增量攔截
"""
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.types import NVARCHAR
import os, datetime, opencc, requests, time, re, json
from dotenv import load_dotenv

load_dotenv()
cc = opencc.OpenCC('s2twp')#語系統一
DB_URL = f"mssql+pymssql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}?charset=utf8"
engine = create_engine(DB_URL, pool_size=5, pool_pre_ping=True)

def get_spotify_client():
    return spotipy.Spotify(auth_manager=SpotifyOAuth(
        client_id=os.getenv('SPOTIPY_CLIENT_ID'), 
        client_secret=os.getenv('SPOTIPY_CLIENT_SECRET'),
        redirect_uri=os.getenv('SPOTIPY_REDIRECT_URI'), 
        scope="user-read-recently-played",
        cache_path=".cache-etl"  # 💡 新增：分析專用鑰匙
    ))
#＃ 資料清洗
def get_lastfm_tags(artist, track):
    key = os.getenv('LASTFM_API_KEY')
    if not key: return "General"
    clean_t = re.sub(r'\(.*?\)|- .*', '', track).strip()
    url = "http://ws.audioscrobbler.com/2.0/"
    params = {"method":"track.getTopTags", "artist":artist, "track":clean_t, "api_key":key, "format":"json"}
    try:
        r = requests.get(url, params=params, timeout=3).json()
        tags = [t['name'] for t in r.get('toptags', {}).get('tag', [])[:3]]
        return ",".join(tags) if tags else "General"
    except: return "Unknown"

## TL
def transform_and_load(raw_items, sp):
    if not raw_items: return 0, [], 0
    data = []
    
    for i in raw_items:
        t = i['track']
        art, trk = cc.convert(t['artists'][0]['name']), cc.convert(t['name'])
        data.append({
            'played_at': pd.to_datetime(i['played_at']).tz_convert('Asia/Taipei').tz_localize(None),#時區轉換
            'track_id': t['id'], 'track_name': trk, 'artist_name': art,
            'album_name': cc.convert(t['album']['name']), 'genres': cc.convert(get_lastfm_tags(art, trk)),
            'duration_ms': t['duration_ms'], 'etl_date': datetime.datetime.now()
        })
        time.sleep(0.1)
    
    df = pd.DataFrame(data).drop_duplicates(subset=['played_at', 'track_id'])
    with engine.begin() as conn:
        df.to_sql('RecentlyPlayed_Staging', conn, if_exists='replace', index=False, 
                  dtype={'track_name': NVARCHAR(500), 'artist_name': NVARCHAR(500), 'genres': NVARCHAR(500)})
        
        # 💡 利用 OUTPUT 精準攔截 INSERT 動作，排除 UPDATE 的干擾
        sql = text("""
            SET NOCOUNT ON;
            DECLARE @Summary TABLE (act NVARCHAR(10), played_at DATETIME, track_name NVARCHAR(500));
            
            MERGE RecentlyPlayed AS T USING RecentlyPlayed_Staging AS S
            ON T.played_at = S.played_at AND T.track_id = S.track_id
            WHEN NOT MATCHED THEN INSERT (played_at, track_id, track_name, artist_name, album_name, genres, duration_ms, etl_date)
            VALUES (S.played_at, S.track_id, S.track_name, S.artist_name, S.album_name, S.genres, S.duration_ms, S.etl_date)
            WHEN MATCHED AND (T.genres IS NULL OR T.genres IN ('Unknown','General')) THEN UPDATE SET T.genres = S.genres
            OUTPUT $action, inserted.played_at, inserted.track_name INTO @Summary;
            
            SELECT played_at, track_name FROM @Summary WHERE act = 'INSERT' ORDER BY played_at ASC;
        """)
        res = conn.execute(sql).fetchall()
        
        # 格式化輸出新增的軌跡清單
        new_tracks = [{"time": pd.to_datetime(row[0]).strftime('%m/%d %H:%M'), "name": row[1]} for row in res]
        
        total = conn.execute(text("SELECT COUNT(*) FROM RecentlyPlayed")).scalar()
        return len(new_tracks), new_tracks, total

def update_system_status(total, next_sync):
    with engine.begin() as conn:
        conn.execute(text("UPDATE SystemStatus SET last_sync_time=GETDATE(), next_sync_time=:ns, current_total_count=:tc WHERE id=1"),
                     {"ns": next_sync, "tc": total})

def send_line(msg):
    tk, uid = os.getenv('LINE_CHANNEL_ACCESS_TOKEN'), os.getenv('LINE_USER_ID')
    if not tk or not uid:
        print("\n⚠️ LINE 異常: 缺乏 TOKEN 或 USER_ID")
        return
    try: 
        resp = requests.post(
            "https://api.line.me/v2/bot/message/push", 
            headers={"Authorization": f"Bearer {tk}", "Content-Type": "application/json"},
            data=json.dumps({"to": uid, "messages": [{"type": "text", "text": msg}]})
        )
        if resp.status_code != 200: print(f"\n⚠️ LINE 拒絕請求: {resp.text}")
    except Exception as e: print(f"\n⚠️ LINE 連線錯誤: {e}")