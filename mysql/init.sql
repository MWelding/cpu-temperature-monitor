CREATE TABLE IF NOT EXISTS measurements (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    timestamp DATETIME(6) NOT NULL COMMENT 'Measurement time in UTC',
    cpu_temperature DECIMAL(5,2) NOT NULL,
    source VARCHAR(100) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
    received_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    UNIQUE KEY unique_measurement (source, timestamp),
    INDEX by_timestamp (timestamp),
    CHECK (cpu_temperature BETWEEN -50 AND 150)
);
