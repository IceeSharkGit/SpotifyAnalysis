"""
🎛 main.py | 職責：增量同步、累積推播與終端機狀態可視化
"""
import os, time, datetime
from dotenv import load_dotenv
from spotify_etl import transform_and_load, get_spotify_client, engine, update_system_status, send_line
from spotify_analytics import SpotifyAnalytics

def main():
    load_dotenv()
    az = SpotifyAnalytics(engine)
    
    #執行定時
    notify_interval = int(os.getenv('NOTIFY_INTERVAL', 21600))
    sync_interval = int(os.getenv('SYNC_INTERVAL', 3600))
    
    # 啟動即觸發
    last_notify = datetime.datetime.now() - datetime.timedelta(seconds=notify_interval)
    accumulated_tracks = [] 
    
    while True:
        try:
            now = datetime.datetime.now()
            print(f"[{now.strftime('%H:%M:%S')}] 🚀 同步中...", end=" ")
            
            sp = get_spotify_client()
            raw = sp.current_user_recently_played(limit=50).get('items', [])
            
            ins, new_tracks, total = transform_and_load(raw, sp)
            accumulated_tracks.extend(new_tracks)
            
            ns = now + datetime.timedelta(seconds=sync_interval)
            update_system_status(total, ns)
            print(f"新增: {ins} | 總量: {total} | 下次更新: {ns.strftime('%H:%M:%S')}")

            # 推播水位線判斷
            if (now - last_notify).total_seconds() >= notify_interval:
                # 💡 核心優化：使用 end="" 與 flush=True 讓完成提示接續在同一行
                print("📲 正在觸發 LINE 推播...", end=" ", flush=True)
                
                d = az.calculate_dynamic_density(az.get_raw_data())
                status, icon = az.get_density_status(d)
                
                count = len(accumulated_tracks)
                if count > 0:
                    lines = [f"• {t['time']} {t['name']}" for t in accumulated_tracks]
                    if count > 30:
                        song_list_str = "\n".join(lines[:30]) + f"\n...及其他 {count - 30} 首"
                    else:
                        song_list_str = "\n".join(lines)
                else:
                    song_list_str = "期間內無新增紀錄"
                
                msg = f"🕒 [Spotify 排程報告]\n● 密度: {d}%\n● 標籤: {status} {icon}\n● 區間新增: {count} 首\n● 總存量: {total}\n\n🎵 新增曲目:\n{song_list_str}"
                
                # 執行推播
                send_line(msg)
                
                # 💡 掛載完成提示
                print("✅ 發送完成！")
                
                last_notify = now
                accumulated_tracks = [] 
                
            time.sleep(sync_interval)
        except Exception as e:
            print(f"\n⚠️ 系統異常: {e}")
            time.sleep(60)

if __name__ == "__main__": main()