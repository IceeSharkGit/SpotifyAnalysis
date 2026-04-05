import streamlit as st
import pandas as pd
import altair as alt

def render_personal(az):
    st.title("👤 Spotify 個人分析：聽覺足跡看板")
    
    # 獲取原始數據
    df = az.get_raw_data()
    df['時長'] = df['duration_ms'].apply(lambda x: f"{int(x/60000)}:{int((x%60000)/1000):02d}")
    
    # 🟢 視覺工程：基於 track_id 生成一致性雜湊封面 (模擬 CDN 且防範 N+1 延遲)
    if 'track_id' in df.columns:
        # 使用 Lorem Picsum 的 Seed 功能，確保同一首歌永遠配對到同一張圖片
        df['專輯封面'] = df['track_id'].apply(lambda x: f"https://picsum.photos/seed/{x}/64/64" if pd.notnull(x) else None)
    else:
        df['專輯封面'] = None
    
    # 🟢 1. 篩選器縮小佈局
    c_f1, c_f2, _ = st.columns([2.2, 2.2, 5.6])
    with c_f1: sd = st.date_input("區間起始", pd.to_datetime("today")-pd.Timedelta(days=30), key="P1_SD_V4")
    with c_f2: ed = st.date_input("區間結束", pd.to_datetime("today"), key="P1_ED_V4")
    
    f_df = df[(df['played_at'] >= pd.to_datetime(sd)) & (df['played_at'] <= pd.to_datetime(ed)+pd.Timedelta(days=1))].copy()

    # 🟢 2. 數據標題台灣用語化
    dens = az.calculate_dynamic_density(f_df)
    status, icon = az.get_density_status(dens)
    m1, m2, m3 = st.columns(3)
    m1.metric("期間累計數", f"{len(f_df)} 首")
    m2.metric("聆聽密度指數", f"{dens}%")
    m3.metric("成癮等級畫像", f"{icon} {status}")

    # 🟢 3. 放大熱力圖
    st.subheader("🕒 關鍵聽覺時段分析 (時段矩陣)")
    hm = az.get_heatmap_data(sd, ed)
    if not hm.empty:
        chart = alt.Chart(hm).mark_rect().encode(
            x=alt.X('hr:O', title="24小時制時段"), 
            y=alt.Y('wd:O', title="星期週期", sort=None), 
            color=alt.Color('cnt:Q', scale=alt.Scale(scheme='greens'), title="播放次數"),
            tooltip=['wd', 'hr', 'cnt']
        ).properties(height=280)
        st.altair_chart(chart, use_container_width=True)

    # 歌手排行榜
    st.subheader("👨‍🎤 品牌忠誠度分析：熱門歌手排行")
    top = az.get_top_artists(sd, ed)
    if not top.empty:
        st.altair_chart(alt.Chart(top.head(10)).mark_bar(color='#1DB954').encode(
            x=alt.X('play_count:Q', title="播放總次數"), 
            y=alt.Y('artist_name:N', sort='-x', title="歌手名稱")
        ), use_container_width=True)

    # 🟢 4. 實裝圖片渲染的營運紀錄表
    st.subheader("📜 營運紀錄細節 (已實裝視覺化封面)")
    
    t_map = {
        '專輯封面': '封面', 
        'played_at': '播放時間', 
        'track_name': '歌曲名稱', 
        'artist_name': '歌手名稱', 
        '時長': '播放長度'
    }
    
    # 確保顯示順序 (封面放第一格)
    display_cols = ['專輯封面', 'played_at', 'track_name', 'artist_name', '時長']

    st.dataframe(
        f_df[display_cols].rename(columns=t_map),
        column_config={
            "封面": st.column_config.ImageColumn("專輯封面", help="視覺化封面 (系統 Hash 模擬)"),
            "播放時間": st.column_config.DatetimeColumn("播放時間", format="YYYY-MM-DD HH:mm"),
        },
        hide_index=True,
        use_container_width=True
    )