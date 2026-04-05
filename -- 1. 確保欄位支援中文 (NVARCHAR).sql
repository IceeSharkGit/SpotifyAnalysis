-- 1. 確保欄位支援中文 (NVARCHAR)
ALTER TABLE RecentlyPlayed ALTER COLUMN track_name NVARCHAR(500);
ALTER TABLE RecentlyPlayed ALTER COLUMN artist_name NVARCHAR(500);
ALTER TABLE RecentlyPlayed ALTER COLUMN album_name NVARCHAR(500);

-- 2. 確保具備曲風欄位
IF NOT EXISTS (SELECT * FROM sys.columns WHERE object_id = OBJECT_ID('RecentlyPlayed') AND name = 'genres')
    ALTER TABLE RecentlyPlayed ADD genres NVARCHAR(500);

-- 3. (選做) 清空受損數據以利重抓
-- TRUNCATE TABLE RecentlyPlayed;