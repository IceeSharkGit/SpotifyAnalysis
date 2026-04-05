import streamlit as st
import plotly.express as px
from google import genai
import os
import time
import warnings
from dotenv import load_dotenv

# ==========================================
# 🟢 1. 系統初始化與 CSS 視覺工程
# ==========================================
current_dir = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(current_dir, ".env")
load_dotenv(env_path)
warnings.filterwarnings("ignore", category=FutureWarning)

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    st.error("❌ 找不到 GEMINI_API_KEY。請檢查 .env 檔案是否存在。")
    st.stop()

client = genai.Client(api_key=api_key)

st.markdown("""
<style>
    html { scroll-behavior: smooth; }
    .main-header {
        background: linear-gradient(135deg, #1DB954 0%, #191414 100%);
        padding: 25px 30px;
        border-radius: 15px;
        box-shadow: 0 8px 30px rgba(0,0,0,0.3);
        margin-bottom: 30px;
        container-type: inline-size;
        display: flex;
        flex-direction: column;
        align-items: center;
    }
    .main-header h1 {
        color: white !important;
        margin: 0 !important;
        font-size: clamp(1rem, 4.1cqw, 4.5rem) !important;
        white-space: nowrap !important;
        width: 100%;
        text-align: center;
        letter-spacing: -1px;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
    }
    .mission-statement {
        color: #E0E0E0;
        font-size: clamp(0.85rem, 1.8vw, 1.1rem);
        line-height: 1.6;
        margin-top: 15px;
        border-left: 5px solid #1DB954;
        padding-left: 20px;
        align-self: flex-start;
    }
    h2 { font-size: clamp(1.4rem, 3.2vw, 2rem) !important; margin-top: 40px !important; }
    h3 { font-size: clamp(1.1rem, 2.8vw, 1.6rem) !important; color: #1DB954 !important; padding-top: 15px; padding-bottom: 10px; }
    .stExpander p { font-size: 1.05rem !important; font-weight: bold !important; color: #1DB954 !important; }
    .sidebar-nav { font-size: 0.9rem; line-height: 1.8; }
    .sidebar-nav a { text-decoration: none !important; color: #B3B3B3; }
    .sidebar-nav a:hover { color: #1DB954; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 🟢 2. 核心 AI 洞察引擎
# ==========================================
@st.cache_data(ttl=43200, show_spinner=False)
def get_gemini_insight(metric_title, df_json, business_value):
    prompt = f"""
    任務：作為 Spotify 數據戰略官，產出極簡變現決策與次世代升級藍圖。
    分析指標：{metric_title}
    【🎯 核心目標】：{business_value}
    輸入數據：{df_json}

    請嚴格依照格式輸出 (總字數 < 160 字)：
    1. 【高潛力特徵】：精確指出數據中哪一項數據最支持目標。
    2. 【戰略槓桿】：提出一個低成本、高 ROI 的具體動作。
    3. 【預期變現】：量化該動作對 LTV 或營收的實質影響。
    4. 【系統擴展藍圖】：評估該指標特性，從「What-if 預測模擬」、「版權成本對接」、「防流失動態警示」、「Webhook 一鍵派發」四維度中挑選最吻合的一項提出升級建議。
    """
    for attempt in range(3):
        try:
            response = client.models.generate_content(model="gemini-3-flash-preview", contents=prompt)
            return response.text
        except Exception as e:
            if "429" in str(e):
                time.sleep((attempt + 1) * 5)
                continue
            return f"⚠️ 洞察引擎異常: {str(e)}"
    return "⚠️ 流量過載，請稍後再試。"

# ==========================================
# 🟢 3. 靜態資源配置
# ==========================================
# 💡 全量 114 曲風台灣營運用語映射字典 ($O(1)$ Hash Map)
GENRE_MAP = {
    'pop': '流行樂', 'mandopop': '華語流行', 'cantopop': '粵語流行', 'j-pop': '日語流行', 'k-pop': '韓語流行',
    'indie-pop': '獨立流行', 'power-pop': '力量流行', 'synth-pop': '合成器流行', 'pop-film': '電影流行配樂',
    'rock': '搖滾', 'alt-rock': '另類搖滾', 'hard-rock': '硬搖滾', 'psych-rock': '迷幻搖滾', 'rock-n-roll': '搖滾樂', 'rockabilly': '鄉村搖滾',
    'indie': '獨立音樂', 'alternative': '另類音樂', 'grunge': '油漬搖滾', 'garage': '車庫搖滾',
    'metal': '金屬樂', 'heavy-metal': '重金屬', 'death-metal': '死金屬', 'black-metal': '黑金屬', 'metalcore': '金屬蕊', 'grindcore': '輾核',
    'punk': '龐克', 'punk-rock': '龐克搖滾', 'hardcore': '硬蕊',
    'hip-hop': '嘻哈', 'rap': '饒舌', 'r-n-b': 'R&B / 節奏藍調', 'soul': '靈魂樂', 'trip-hop': '迷幻嘻哈',
    'edm': '電音', 'electronic': '電子樂', 'electro': '電氣', 'dance': '舞曲',
    'house': '浩室', 'deep-house': '深沉浩室', 'chicago-house': '芝加哥浩室', 'progressive-house': '前衛浩室',
    'techno': 'Techno', 'detroit-techno': '底特律 Techno', 'minimal-techno': '極簡 Techno',
    'trance': '勸世 (Trance)', 'dubstep': 'Dubstep', 'drum-and-bass': '鼓打貝斯 (DnB)', 'idm': '智能舞曲',
    'disco': '迪斯可', 'club': '俱樂部舞曲', 'party': '派對音樂', 'hardstyle': '硬派 (Hardstyle)', 'breakbeat': '碎拍',
    'acoustic': '不插電', 'chill': '弛放', 'ambient': '環境音', 'sleep': '舒眠', 'study': 'K書/專注',
    'happy': '愉悅/正向', 'sad': '悲傷/抒情', 'romance': '浪漫抒情', 'emo': '情緒搖滾 (Emo)',
    'comedy': '喜劇/脫口秀', 'anime': 'ACG/動漫', 'kids': '幼兒音樂', 'children': '兒童音樂', 'disney': '迪士尼',
    'jazz': '爵士', 'classical': '古典樂', 'piano': '鋼琴演奏', 'guitar': '吉他演奏',
    'blues': '藍調', 'gospel': '福音音樂', 'opera': '歌劇', 'show-tunes': '音樂劇', 'singer-songwriter': '創作歌手', 'songwriter': '詞曲創作', 'new-age': '新世紀音樂',
    'world-music': '世界音樂', 'country': '鄉村音樂', 'honky-tonk': '鄉村酒館', 'bluegrass': '藍草音樂',
    'latin': '拉丁', 'latino': '拉丁流行', 'salsa': '莎莎', 'tango': '探戈',
    'reggae': '雷鬼', 'dancehall': '舞廳雷鬼', 'dub': '迴響雷鬼', 'reggaeton': '雷鬼凍',
    'brazil': '巴西音樂', 'samba': '森巴', 'mpb': '巴西流行音樂', 'pagode': '帕戈吉', 'sertanejo': '巴西鄉村', 'forro': '佛羅',
    'french': '法語流行', 'german': '德語流行', 'swedish': '瑞典流行', 'spanish': '西班牙語',
    'british': '英倫', 'indian': '印度音樂', 'turkish': '土耳其音樂', 'iranian': '伊朗音樂', 'malay': '馬來音樂', 'indonesian': '印尼流行',
    'j-rock': '日系搖滾', 'j-dance': '日語舞曲', 'j-idol': '日本偶像',
    'folk': '民謠', 'ska': '斯卡 (Ska)', 'goth': '哥德', 'groove': '律動'
}

# 💡 修改後 (對齊 personal_dashboard.py 的視覺警示體驗)
def map_genre(g): return GENRE_MAP.get(str(g).lower(), f"未知 / {str(g).title()}")

# ==========================================
# 🟢 4. 主渲染函數與 UI 佈局
# ==========================================
def render_business(az):
    st.markdown("""
    <div class="main-header">
        <h1>💰 Spotify 商業分析：營運用戶與資產決策</h1>
        <div class="mission-statement">
            本儀表板定位為 <b>Spotify 戰情室 L2 決策終端</b>。透過 SQL 聚合轉譯數萬筆原始聆聽日誌與聲學特徵，
            由 AI 幕僚定位「冷門爆款」與「用戶情緒門檻」，旨在消除營運盲區，將數據資本轉化為具備高 ROI 的變現策略與 LTV 增長。
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    if "refresh_all" not in st.session_state: st.session_state.refresh_all = False

    with st.sidebar:
        st.header("📢 決策控制中心")
        if st.button("🚀 一鍵刷新所有 AI 洞察", use_container_width=True): st.session_state.refresh_all = True
        st.markdown("---")
        st.markdown("📑 **目錄跳轉**")
        st.markdown("""
        <div class="sidebar-nav">
            <a href='#p1'>👤 板塊一：用戶輪廓</a><br>
            <a href='#m1'>　↳ 情緒時鐘同步率</a><br>
            <a href='#m2'>　↳ 音樂同溫層跳脫</a><br>
            <a href='#m3'>　↳ 節奏疲勞耐受度</a><br>
            <a href='#m4'>　↳ 線下展演狂熱</a><br><br>
            <a href='#p2'>💹 板塊二：商品價值</a><br>
            <a href='#m5'>　↳ 冷門爆款套利</a><br>
            <a href='#m6'>　↳ 前奏抓耳生存率</a><br>
            <a href='#m7'>　↳ 情境白噪音含金</a><br>
            <a href='#m8'>　↳ 流派時段黃金交叉</a>
        </div>
        """, unsafe_allow_html=True)

    def r_m(t, anchor_id, df, fig, scenario, logic, value, formula, notes, base, warn=False):
        st.markdown(f"<h3 id='{anchor_id}'>{t}</h3>", unsafe_allow_html=True)
        
        with st.expander("📊 底層計量模型", expanded=False):
            st.markdown("**🔢 核心計算公式**")
            st.latex(formula)
            st.markdown("**💡 變數定義與說明**")
            st.write(notes)
            st.markdown("**📋 數據採樣與計算基準**")
            st.info(base)
        
        merged_val = f"{scenario.strip('。')}。{value.strip('。')}。"
        if warn: st.warning(f"💎 **商業價值：** {merged_val}")
        else: st.success(f"💎 **商業價值：** {merged_val}")
            
        st.info(f"💡 **白話運作解析：** {logic}")
        
        fig.update_layout(margin=dict(l=20, r=20, t=30, b=20), height=580, hoverlabel=dict(font_size=16, font_family="sans-serif"))
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("🤖 **AI 數據洞察**")
        state_key = f"insight_{anchor_id}"
        if state_key not in st.session_state: st.session_state[state_key] = None
        
        if st.button(f"生成單一策略 ({anchor_id})", key=f"btn_{anchor_id}") or st.session_state.refresh_all:
            with st.spinner("幕僚研析中..."):
                st.session_state[state_key] = get_gemini_insight(t, df.to_json(orient="records", force_ascii=False), value)
        
        if st.session_state[state_key]: st.write(st.session_state[state_key])
        else: st.caption("點擊按鈕獲取專屬變現策略。")
        st.markdown("<br>", unsafe_allow_html=True)

    # ==========================================
    # 執行指標渲染 (Top-N 視覺降噪實裝)
    # ==========================================
    st.markdown("<h2 id='p1'>👤 板塊一：用戶使用輪廓 (精準推薦與客製化體驗)</h2>", unsafe_allow_html=True)
    
    d11 = az.get_l2_metric(11).rename(columns={'h': '播放時段 (時)', 'e': '能量強度 (0-1)', 'v': '情緒正向度 (0-1)'})
    fig1 = px.line(d11.sort_values(by="播放時段 (時)"), x="播放時段 (時)", y=["能量強度 (0-1)", "情緒正向度 (0-1)"])
    fig1.update_xaxes(tickmode='linear', dtick=1)
    r_m("指標一：情緒時鐘同步率", "m1", d11, fig1, 
        "情緒導航", 
        "結合日誌播放時間與母資料的情緒正向度，觀察特定受眾在一天中不同時段的偏好軌跡。", 
        "掌握用戶隨生理時鐘波動的心理狀態，實現「懂你」的精準推薦",
        r"MoodIndex_{h} = \frac{Energy_{h} + Valence_{h}}{2}", 
        "* **MoodIndex**：當前時段的情緒特徵指標。\n* **Energy**：音訊的能量強度（高者多為電子、快歌）。\n* **Valence**：情緒的正向度（高者較為輕快愉悅）。",
        "針對每小時 (Hour) 之音訊特徵（如能量與正向度）進行聚合 (Aggregation) 後取平均值。")

    # 🟢 指標二：限制 Top 15 消除標籤擠壓
    d12 = az.get_l2_metric(12).rename(columns={'g': '音樂流派', 'cr': '平均完播率 (%)'})
    d12['音樂流派'] = d12['音樂流派'].apply(map_genre)
    d12_s = d12.sort_values(by="平均完播率 (%)", ascending=False).head(15) 
    fig2 = px.bar(d12_s, x="音樂流派", y="平均完播率 (%)", color="音樂流派")
    fig2.update_layout(showlegend=False)
    fig2.update_xaxes(tickmode='linear', tickangle=-45)
    r_m("指標二：音樂同溫層跳脫率", "m2", d12_s, fig2, 
        "預防聽膩", 
        "追蹤用戶聽了非主要偏好流派的歌曲時，其播放完成度是否大於 80%。(為求便讀性，圖表僅顯示 Top 15 流派)", 
        "打破推薦繭房，透過輕微探索降低「內容倦怠」，有效延長訂閱生命週期",
        r"ExploreRate = \frac{Count(CR > 0.8 \cap Genre \notin Top3)}{TotalPlayed}", 
        "* **ExploreRate**：用戶嘗試新曲風的成功率。\n* **CR**：完播率（Completion Rate）。\n* **Genre ∉ Top3**：系統排除該用戶過往最常聆聽的前三大流派標籤。",
        "排除用戶最常聆聽的前三大曲風標籤 (Top 3 Genres) 後，計算其餘探索型曲目的完播率。")

    d13 = az.get_l2_metric(13).rename(columns={'x': '節奏BPM (拍/分)', 'y': '平均完播率 (%)'})
    d13_s = d13.sort_values(by="節奏BPM (拍/分)")
    fig3 = px.line(d13_s, x="節奏BPM (拍/分)", y="平均完播率 (%)", markers=True)
    r_m("指標三：節奏疲勞耐受度", "m3", d13_s, fig3, 
        "體驗調度", 
        "計算單一用戶在連續播放高節奏歌曲時，第幾首開始會出現秒切歌的斷層行為。", 
        "像健身教練調控訓練強度，在用戶疲勞前適時安插緩和曲目，增加停留時長",
        r"Threshold = \max(n) \text{ s.t. } \forall i \in [1,n], BPM_i > 120", 
        "* **Threshold**：連續推播快歌的數量上限。\n* **BPM**：每分鐘節拍數（Beats Per Minute），指標界定 > 120 為快歌區間。",
        "針對連續推播高節奏 (BPM > 120) 曲目時，觸發使用者秒切歌 (Skip) 行為的時序閾值分析。", True)

    d14 = az.get_l2_metric(14).rename(columns={'g': '音樂流派', 'live': '現場感指標 (0-1)', 'cr': '留存完播率 (%)'})
    d14['音樂流派'] = d14['音樂流派'].apply(map_genre)
    d14_s = d14.sort_values(by="現場感指標 (0-1)", ascending=False).head(20) # 預防散佈圖文字重疊
    fig4 = px.scatter(d14_s, x="現場感指標 (0-1)", y="留存完播率 (%)", text="音樂流派", size="留存完播率 (%)", color="音樂流派")
    r_m("指標四：線下展演狂熱指數", "m4", d14_s, fig4, 
        "O2O 套利", 
        "擷取 Liveness 特徵留存率，定位高毛利實體演唱會票務之潛在 O2O 導購客群。", 
        "識別對「實體氛圍」有極高渴求的受眾，將流量精準導向演唱會與票務市場",
        r"LiveScore = Liveness \times CompletionRate", 
        "* **LiveScore**：線下活動轉化潛力分數。\n* **Liveness**：聲學參數中的現場感、錄音環境的開放度。\n* **CompletionRate**：用戶對於該現場感歌曲的完整播放比例。",
        "將音檔的現場感聲學參數 (Liveness) 與實際播放留存率進行加權乘積 (Weighted Product) 計算。")

    st.markdown("<h2 id='p2'>💹 板塊二：音樂商品價值 (資產體檢與爆款挖掘)</h2>", unsafe_allow_html=True)
    
    d21 = az.get_l2_metric(21).rename(columns={'track_name': '歌曲名稱', 'popularity': '市場流行度 (0-100)', 'cr': '平台完播率 (%)', 'cnt': '觸發次數 (次)'})
    fig5 = px.scatter(d21, x="市場流行度 (0-100)", y="平台完播率 (%)", size="觸發次數 (次)", hover_name="歌曲名稱", color="平台完播率 (%)", color_continuous_scale="Reds")
    r_m("指標五：冷門爆款套利空間", "m5", d21, fig5, 
        "低成本採購", 
        "篩選出全網流行度極低，但在我們日誌中卻擁有極高完播率的曲目。", 
        "在歌曲走紅全球前，於內部先行偵測爆發潛力，以極低成本鎖定高利潤版權",
        r"ArbitrageGap = CR_{Platform} - Popularity_{Global}", 
        "* **ArbitrageGap**：市場預期差、套利空間。\n* **CR_Platform**：本系統內部用戶的真實完播率。\n* **Popularity_Global**：Spotify 全域市場的流行度權重。",
        "比對 Spotify 內部平台的高完播率與外部全網流行度 (Popularity) 所計算出的離群值殘差 (Residuals)。")

    # 🟢 指標六：限制 Top 15 消除標籤擠壓
    d22 = az.get_l2_metric(22).rename(columns={'g': '音樂流派', 'cr': '前奏存活率 (%)'})
    d22['音樂流派'] = d22['音樂流派'].apply(map_genre)
    d22_s = d22.sort_values(by="前奏存活率 (%)", ascending=False).head(15)
    fig6 = px.bar(d22_s, x="音樂流派", y="前奏存活率 (%)", color="音樂流派")
    fig6.update_layout(showlegend=False)
    fig6.update_xaxes(tickmode='linear', tickangle=-45)
    r_m("指標六：前奏抓耳生存率", "m6", d22_s, fig6, 
        "社交內容篩選", 
        "針對高響度或高能量的歌曲，檢視其前 10% 播放時間內的流失率。(圖表聚焦 Top 15)", 
        "定位具備「TikTok 傳播基因」的曲目，強化社群行銷與短影音授權營收",
        r"SurvivalRate = \frac{PlayedTime(10\%)}{TotalTime} \text{ where } Skip = False", 
        "* **SurvivalRate**：用戶挺過前奏的存活率。\n* **PlayedTime(10%)**：歌曲前 10% 的播放區間（通常為前 20-30 秒）。",
        "針對單曲前導期（前 10% 播放長度，約前 30 秒內）的即時跳脫率 (Drop-off Rate) 抓取基準。")

    d23 = az.get_l2_metric(23).rename(columns={'g': '音樂流派', 'inst': '純器樂比例 (0-1)', 'total_m': '總聆聽時數 (小時)'})
    d23['音樂流派'] = d23['音樂流派'].apply(map_genre)
    fig7 = px.scatter(d23, x="純器樂比例 (0-1)", y="總聆聽時數 (小時)", size="總聆聽時數 (小時)", color="音樂流派")
    r_m("指標七：情境白噪音含金量", "m7", d23, fig7, 
        "低耗能流量池", 
        "找出高器樂度、低人聲，且總播放時長極高的歌曲。", 
        "利用低版權成本的背景音樂撐起高總聆聽時長，穩定平台基礎活躍指標",
        r"BGMValue = Instrumentalness \times \ln(TotalTime)", 
        "* **BGMValue**：背景音樂資產價值評分。\n* **Instrumentalness**：純器樂程度（越高代表越無人聲干擾）。\n* **TotalTime**：累計聆聽時數（取自然對數以平衡極端離群值）。",
        "結合純器樂比例 (Instrumentalness) 與總聆聽時長之自然對數 (Logarithm) 轉換加權模型。")

    # 🟢 指標八：擷取完播率最高的 Top 15 流派進入熱力圖
    d24 = az.get_l2_metric(24).rename(columns={'h': '播放時段 (時)', 'g': '音樂流派', 'cr': '時段完播率 (%)'})
    d24['音樂流派'] = d24['音樂流派'].apply(map_genre)
    top_g8 = d24.groupby('音樂流派')['時段完播率 (%)'].mean().nlargest(15).index
    d24_s = d24[d24['音樂流派'].isin(top_g8)]
    fig8 = px.density_heatmap(d24_s, x="播放時段 (時)", y="音樂流派", z="時段完播率 (%)")
    fig8.update_xaxes(tickmode='linear', dtick=1)
    fig8.update_yaxes(tickmode='linear')
    r_m("指標八：流派時段黃金交叉", "m8", d24_s, fig8, 
        "動態版位變現", 
        "將特定時段內完播率極高的流派視為數位房地產。(鎖定全域完播率 Top 15 流派)", 
        "定位不同時段的「流量地王」，將廣告位賣給當時轉化率最高的音樂流派",
        r"Stickiness_{h,g} = Heatmap(Hour, Genre, CR)", 
        "* **Stickiness**：流派與時段的黏性權重。\n* **Heatmap**：二維熱點陣列，用於定位高流量轉化區間。",
        "建立以「播放時段」與「音樂流派」為雙維度陣列，標定高完播率熱點 (Heatmap) 的分布區間。")

    if st.session_state.refresh_all: st.session_state.refresh_all = False