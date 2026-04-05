-- 1. 修正營運表 (RecentlyPlayed)
ALTER TABLE RecentlyPlayed ALTER COLUMN track_name NVARCHAR(MAX);
ALTER TABLE RecentlyPlayed ALTER COLUMN artist_name NVARCHAR(MAX);
ALTER TABLE RecentlyPlayed ALTER COLUMN album_name NVARCHAR(MAX);

-- 2. 修正母資料表 (Kaggle_Tracks) 
-- 💡 注意：Kaggle 原始欄位名通常為 'artists'
ALTER TABLE Kaggle_Tracks ALTER COLUMN track_name NVARCHAR(MAX);
ALTER TABLE Kaggle_Tracks ALTER COLUMN artists NVARCHAR(MAX); -- 修正此處命名
ALTER TABLE Kaggle_Tracks ALTER COLUMN album_name NVARCHAR(MAX);