-- 1. 確保主表欄位支援 Unicode 且具備曲風欄位
IF OBJECT_ID('RecentlyPlayed', 'U') IS NULL
CREATE TABLE RecentlyPlayed (
    played_at DATETIME,
    track_id VARCHAR(50),
    track_name NVARCHAR(500),
    artist_name NVARCHAR(500),
    album_name NVARCHAR(500),
    genres NVARCHAR(500),
    duration_ms BIGINT,
    etl_date DATETIME,
    PRIMARY KEY (played_at, track_id)
);

-- 2. 建立系統狀態表
IF OBJECT_ID('SystemStatus', 'U') IS NULL
BEGIN
    CREATE TABLE SystemStatus (
        id INT PRIMARY KEY CHECK (id = 1),
        last_sync_time DATETIME,
        next_sync_time DATETIME,
        current_total_count INT
    );
    INSERT INTO SystemStatus (id, last_sync_time, next_sync_time, current_total_count) 
    VALUES (1, GETDATE(), GETDATE(), 0);
END