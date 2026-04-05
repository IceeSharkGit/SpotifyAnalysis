"""
🛠 setup_mock_db.py | 職責：生成商業預測模擬資料並寫入獨立資料表 (階段一核心)
"""
import pandas as pd
import numpy as np
import random
import os
from datetime import datetime, timedelta
from typing import Iterator

# 核心優化 1：跨檔案引用既有資料庫連線，確保與 ETL 使用相同帳密與 DB
from spotify_etl import engine 

# 核心優化 2：動態鎖定當前腳本所在的絕對路徑，防範相對路徑偏移
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, 'dataset.csv')

# O(1)
def mock_data_generator(tracks_pool: list, sleeper_pool: list, total_records: int = 100000, batch_size: int = 10000) -> Iterator[pd.DataFrame]:
    """
    高重用性 $O(1)$ 生成器：以 yield 批次釋放記憶體，確保 8GB RAM 穩定運行。
    """
    records = []
    base_time = datetime.now() - timedelta(days=90) 
    
    try:
        for i in range(1, total_records + 1):
            user_id = f"USER_{random.randint(1, 100):03d}"
            
            # 預埋特徵：2% 機率強制觸發冷門爆款
            # 每次生成紀錄時，擲出一個 0.0 到 1.0 的均勻浮點數
            # 製造常態分布
            if random.random() < 0.02 and sleeper_pool:
                track_id = random.choice(sleeper_pool)
                completion = random.uniform(0.9, 1.0) 
            else:
                track_id = random.choice(tracks_pool)
                completion = np.random.beta(0.5, 0.5) 
            
            listen_time = base_time + timedelta(minutes=random.randint(0, 129600))
            
            records.append({
                "user_id": user_id,
                "track_id": track_id,
                "played_at": listen_time.strftime("%Y-%m-%d %H:%M:%S"),
                "completion_rate": round(completion, 2)
            })
            
            # $O(1)$ 記憶體防溢位：達標即 yield 並清空
            if i % batch_size == 0:
                yield pd.DataFrame(records)
                records.clear() 
                
        if records:
            yield pd.DataFrame(records)
            
    except Exception as e:
        print(f"❌ 生成器於第 {i} 筆嚴重中斷。錯誤: {str(e)}")
        raise

def main():
    print("啟動階段一：數據造浪引擎...")
    try:
        if not os.path.exists(CSV_PATH):
            raise FileNotFoundError(f"找不到檔案，請確認 {CSV_PATH} 是否存在。")

        print("📥 正在讀取 Kaggle 母資料...")
        tracks_df = pd.read_csv(CSV_PATH)
        tracks_df = tracks_df.drop_duplicates(subset=['track_id'])
        
        print("💾 正在覆寫 Kaggle_Tracks 資料表...")
        tracks_df.to_sql('Kaggle_Tracks', con=engine, if_exists='replace', index=False)
        
        track_ids = tracks_df['track_id'].dropna().tolist()
        sleeper_hits_pool = tracks_df[tracks_df['popularity'] < 10]['track_id'].head(10).tolist()
        
        print("⏳ 開始生成並批次寫入 100,000 筆 Mock_Logs...")
        is_first_batch = True 
        
        for batch_df in mock_data_generator(track_ids, sleeper_hits_pool):
            mode = 'replace' if is_first_batch else 'append'
            batch_df.to_sql('Mock_Logs', con=engine, if_exists=mode, index=False)
            is_first_batch = False
            print(f"  ✅ 成功打入 {len(batch_df)} 筆批次資料...")
            
        print("🎉 階段一建置完成！實體隔離雙軌架構已準備就緒。")
        
    except Exception as e:
        print(f"❌ 系統執行異常: {str(e)}")

if __name__ == "__main__":
    main()