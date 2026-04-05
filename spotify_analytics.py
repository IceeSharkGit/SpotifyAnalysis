import pandas as pd
from sqlalchemy import text

class SpotifyAnalytics:
    def __init__(self, engine):
        self.engine = engine

    # === L1: 個人分析數據源 (封裝鎖定) ===
    def get_raw_data(self):
        with self.engine.connect() as conn:
            # 物理隔離 album_name 防止編碼干擾 [cite: 2026-02-25]
            # 💡 安全擴充：提取 track_id，作為前端渲染封面之錨點，不干涉其他指標
            sql = "SELECT played_at, track_id, track_name, artist_name, duration_ms, genres FROM RecentlyPlayed ORDER BY played_at DESC"
            return pd.read_sql(sql, conn)

    def calculate_dynamic_density(self, df):
        if df.empty: return 0.0
        total_m = df['duration_ms'].sum() / 60000
        days = max((df['played_at'].max() - df['played_at'].min()).days, 1)
        return round((total_m / (days * 1440)) * 100, 2)

    def get_density_status(self, d):
        # 💡 五階層 LTV 分眾邏輯
        tiers = [
            (25, "狂熱佈道者", "👑"),
            (15, "重度成癮", "🔥"),
            (5, "穩定聆聽", "🎵"),
            (1, "輕度潛水", "☕"),
            (0, "瀕臨流失", "⚠️")
        ]
        for threshold, label, icon in tiers:
            if d >= threshold:
                return label, icon
        return "靜止無數據", "🪦"

    def get_heatmap_data(self, sd, ed):
        sql = "SELECT DATEPART(hour, played_at) as hr, DATENAME(weekday, played_at) as wd, COUNT(*) as cnt FROM RecentlyPlayed WHERE played_at >= :sd AND played_at <= :ed GROUP BY DATENAME(weekday, played_at), DATEPART(hour, played_at)"
        with self.engine.connect() as conn: return pd.read_sql(text(sql), conn, params={'sd': sd, 'ed': ed})

    def get_top_artists(self, sd, ed):
        sql = "SELECT TOP 10 artist_name, COUNT(*) as play_count FROM RecentlyPlayed WHERE played_at >= :sd AND played_at <= :ed GROUP BY artist_name ORDER BY play_count DESC"
        with self.engine.connect() as conn: return pd.read_sql(text(sql), conn, params={'sd': sd, 'ed': ed})

    # === L2: 商業分析八大指標聚合 ===
    def get_l2_metric(self, mid):
        queries = {
            11: "SELECT DATEPART(hour, L.played_at) as h, AVG(T.energy) as e, AVG(T.valence) as v FROM Mock_Logs L INNER JOIN Kaggle_Tracks T ON L.track_id = T.track_id GROUP BY DATEPART(hour, L.played_at)",
            12: "SELECT T.track_genre as g, AVG(L.completion_rate) as cr FROM Mock_Logs L INNER JOIN Kaggle_Tracks T ON L.track_id = T.track_id GROUP BY T.track_genre",
            13: "SELECT CAST(ROUND(T.tempo, -1) AS INT) as x, AVG(L.completion_rate) as y FROM Mock_Logs L INNER JOIN Kaggle_Tracks T ON L.track_id = T.track_id GROUP BY CAST(ROUND(T.tempo, -1) AS INT)",
            14: "SELECT T.track_genre as g, AVG(T.liveness) as live, AVG(L.completion_rate) as cr FROM Mock_Logs L INNER JOIN Kaggle_Tracks T ON L.track_id = T.track_id GROUP BY T.track_genre",
            21: "SELECT T.track_name, T.popularity, AVG(L.completion_rate) as cr, COUNT(*) as cnt FROM Mock_Logs L INNER JOIN Kaggle_Tracks T ON L.track_id = T.track_id WHERE T.popularity < 20 GROUP BY T.track_name, T.popularity HAVING COUNT(*) > 10",
            22: "SELECT T.track_genre as g, AVG(L.completion_rate) as cr FROM Mock_Logs L INNER JOIN Kaggle_Tracks T ON L.track_id = T.track_id WHERE T.energy > 0.7 GROUP BY T.track_genre",
            23: "SELECT T.track_genre as g, AVG(T.instrumentalness) as inst, SUM(T.duration_ms)/60000 as total_m FROM Kaggle_Tracks T GROUP BY T.track_genre",
            24: "SELECT DATEPART(hour, L.played_at) as h, T.track_genre as g, AVG(L.completion_rate) as cr FROM Mock_Logs L INNER JOIN Kaggle_Tracks T ON L.track_id = T.track_id GROUP BY DATEPART(hour, L.played_at), T.track_genre"
        }
        sql_str = queries[mid]
        with self.engine.connect() as conn:
            return pd.read_sql(text(sql_str), conn, params={})