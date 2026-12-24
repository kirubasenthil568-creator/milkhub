-- ==============================================================
-- Milk Hub - Complete Production MySQL Database Schema
-- Charset: utf8mb4 | Collation: utf8mb4_0900_ai_ci
-- ==============================================================

SET FOREIGN_KEY_CHECKS = 0;

-- 1. Authors Table (Milk collection centres / dairy owners)
CREATE TABLE IF NOT EXISTS `authors` (
  `author_id` VARCHAR(20) NOT NULL,
  `author_name` VARCHAR(100) NOT NULL,
  `phone` VARCHAR(20) NOT NULL,
  `password` VARCHAR(255) NOT NULL,
  `email` VARCHAR(100) DEFAULT NULL,
  `profile_photo` VARCHAR(255) DEFAULT NULL,
  `milk_center_name` VARCHAR(255) DEFAULT NULL,
  `sms_enabled` TINYINT DEFAULT 0,
  `analyzer_required` TINYINT DEFAULT 0,
  `address` VARCHAR(255) DEFAULT NULL,
  `gstin` VARCHAR(20) DEFAULT NULL,
  `bank_account_no` VARCHAR(50) DEFAULT NULL,
  `ifsc_code` VARCHAR(20) DEFAULT NULL,
  `bank_name` VARCHAR(100) DEFAULT NULL,
  `latitude` DECIMAL(10,8) DEFAULT NULL,
  `longitude` DECIMAL(11,8) DEFAULT NULL,
  PRIMARY KEY (`author_id`),
  UNIQUE KEY `idx_authors_phone` (`phone`),
  UNIQUE KEY `idx_authors_email` (`email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 2. Users Table (Farmers / milk suppliers)
CREATE TABLE IF NOT EXISTS `users` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` VARCHAR(20) NOT NULL,
  `user_name` VARCHAR(100) NOT NULL,
  `phone` VARCHAR(20) NOT NULL,
  `password` VARCHAR(255) NOT NULL,
  `author_id` VARCHAR(20) DEFAULT NULL,
  `login_id` VARCHAR(30) DEFAULT NULL,
  `profile_photo` VARCHAR(255) DEFAULT NULL,
  `rfid_tag` VARCHAR(100) DEFAULT NULL,
  `aadhar_no` VARCHAR(20) DEFAULT NULL,
  `aadhar_enc` TEXT DEFAULT NULL,
  `aadhar_last4` CHAR(4) DEFAULT NULL,
  `bank_account_no` VARCHAR(50) DEFAULT NULL,
  `ifsc_code` VARCHAR(20) DEFAULT NULL,
  `bank_name` VARCHAR(100) DEFAULT NULL,
  `collection_agent` VARCHAR(100) DEFAULT NULL,
  `user_name_local` VARCHAR(150) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_author_user_unique` (`author_id`, `user_id`),
  KEY `idx_users_phone` (`phone`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 3. Milk Records Table (Daily morning / evening milk collections)
CREATE TABLE IF NOT EXISTS `milk_records` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `author_id` VARCHAR(255) DEFAULT NULL,
  `user_id` VARCHAR(50) DEFAULT NULL,
  `user_name` VARCHAR(100) DEFAULT NULL,
  `date` DATE DEFAULT NULL,
  `shift` VARCHAR(10) DEFAULT NULL,
  `milk_type` VARCHAR(20) DEFAULT 'Cow',
  `quantity` DECIMAL(10,2) DEFAULT NULL,
  `fat` DECIMAL(5,2) DEFAULT NULL,
  `clr` FLOAT DEFAULT NULL,
  `snf` DECIMAL(5,2) DEFAULT NULL,
  `per_litre` DECIMAL(10,2) DEFAULT NULL,
  `total_amount` DECIMAL(10,2) DEFAULT NULL,
  `adulteration_urea` VARCHAR(20) DEFAULT 'Negative',
  `adulteration_starch` VARCHAR(20) DEFAULT 'Negative',
  `adulteration_detergent` VARCHAR(20) DEFAULT 'Negative',
  `adulteration_water` DECIMAL(5,2) DEFAULT 0.00,
  `payment_status` VARCHAR(20) DEFAULT 'Pending',
  `payment_utr` VARCHAR(50) DEFAULT NULL,
  `payment_date` TIMESTAMP NULL DEFAULT NULL,
  `incentive_applied` DECIMAL(10,2) DEFAULT 0.00,
  `ts_value` DECIMAL(6,3) DEFAULT NULL,
  `source` ENUM('MANUAL','MANUAL_OVERRIDE','ANALYZER') DEFAULT 'MANUAL',
  `analyzer_reading_id` INT NULL DEFAULT NULL,
  `override_reason` VARCHAR(255) NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_milk_records_user_date` (`user_id`, `date`),
  KEY `idx_milk_records_author_date` (`author_id`, `date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 4. Feed Details Table (Cattle feed sales & deductions)
CREATE TABLE IF NOT EXISTS `feed_details` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `author_id` VARCHAR(255) DEFAULT NULL,
  `user_id` VARCHAR(50) DEFAULT NULL,
  `date` DATE DEFAULT NULL,
  `feed_type` VARCHAR(100) DEFAULT NULL,
  `quantity` DECIMAL(10,2) DEFAULT NULL,
  `amount` DECIMAL(10,2) DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_feed_author_user` (`author_id`, `user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 5. Rate Charts Table (Fat & SNF pricing matrices)
CREATE TABLE IF NOT EXISTS `rate_charts` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `author_id` VARCHAR(20) NOT NULL,
  `milk_type` VARCHAR(20) DEFAULT 'Cow',
  `ts1` DECIMAL(5,2) NOT NULL,
  `ts2` DECIMAL(5,2) NOT NULL,
  `kgfat` DECIMAL(5,2) NOT NULL,
  `rate_inc` DECIMAL(5,2) DEFAULT 0.00,
  `deleted_at` TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_rate_charts_author` (`author_id`, `milk_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 6. Feed Types Table (Cattle feed product catalog & inventory)
CREATE TABLE IF NOT EXISTS `feed_types` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `author_id` VARCHAR(20) NOT NULL,
  `feed_name` VARCHAR(100) NOT NULL,
  `feed_type` VARCHAR(100) NOT NULL,
  `stock_quantity` DECIMAL(10,2) DEFAULT 100.00,
  `unit_price` DECIMAL(10,2) DEFAULT 0.00,
  PRIMARY KEY (`id`),
  KEY `idx_feed_types_author` (`author_id`),
  FOREIGN KEY (`author_id`) REFERENCES `authors`(`author_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 7. Milk Records Audit Table (Tamper-evident edit tracking)
CREATE TABLE IF NOT EXISTS `milk_records_audit` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `record_id` INT NOT NULL,
  `changed_by` VARCHAR(100) NOT NULL,
  `changed_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  `field_name` VARCHAR(50) NOT NULL,
  `old_value` VARCHAR(100) NOT NULL,
  `new_value` VARCHAR(100) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_audit_record` (`record_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 8. Disputes Table (Farmer queries & grievance resolutions)
CREATE TABLE IF NOT EXISTS `disputes` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `record_id` INT NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `author_id` VARCHAR(50) NOT NULL,
  `query_text` TEXT NOT NULL,
  `status` VARCHAR(20) DEFAULT 'open',
  `resolution_note` TEXT,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  `resolved_at` TIMESTAMP NULL,
  PRIMARY KEY (`id`),
  KEY `idx_disputes_author` (`author_id`),
  KEY `idx_disputes_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 9. Update Requests Table (Profile change requests)
CREATE TABLE IF NOT EXISTS `update_requests` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `author_id` VARCHAR(255) DEFAULT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `field_name` VARCHAR(50) NOT NULL,
  `new_value` VARCHAR(255) NOT NULL,
  `status` VARCHAR(20) DEFAULT 'pending',
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_update_requests_author` (`author_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 10. Farmer Notifications Table
CREATE TABLE IF NOT EXISTS `farmer_notifications` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `title` VARCHAR(150) NOT NULL,
  `message` TEXT NOT NULL,
  `is_read` TINYINT DEFAULT 0,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  KEY `idx_farmer_notif_lookup` (`author_id`, `user_id`, `is_read`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 11. Farmer Requests Table (Cash advance and feed order requests)
CREATE TABLE IF NOT EXISTS `farmer_requests` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `request_type` ENUM('CASH_ADVANCE','FEED_ORDER') NOT NULL,
  `feed_type` VARCHAR(100) NULL,
  `quantity` DECIMAL(10,2) NULL,
  `amount` DECIMAL(10,2) NULL,
  `note` VARCHAR(255) NULL,
  `status` ENUM('PENDING','APPROVED','REJECTED','CANCELLED') DEFAULT 'PENDING',
  `admin_note` VARCHAR(255) NULL,
  `decided_at` DATETIME NULL,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  KEY `idx_farmer_req_author` (`author_id`),
  KEY `idx_farmer_req_user` (`user_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 12. Advances Table (Disbursed cash advances & recoveries)
CREATE TABLE IF NOT EXISTS `advances` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `date` DATE NOT NULL,
  `amount` DECIMAL(10,2) NOT NULL,
  `recovered` DECIMAL(10,2) DEFAULT 0.00,
  `status` ENUM('OPEN','CLEARED') DEFAULT 'OPEN',
  `request_id` INT NULL,
  KEY `idx_advances_author_user` (`author_id`, `user_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 13. Animals Table (Livestock profiles)
CREATE TABLE IF NOT EXISTS `animals` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `tag_no` VARCHAR(50) NOT NULL,
  `name` VARCHAR(100) DEFAULT NULL,
  `species` ENUM('COW','BUFFALO') NOT NULL,
  `breed` VARCHAR(100) DEFAULT NULL,
  `date_of_birth` DATE NULL,
  `lactation_no` INT DEFAULT 1,
  `status` ENUM('ACTIVE','INACTIVE','SOLD','DECEASED') DEFAULT 'ACTIVE',
  `photo_url` VARCHAR(255) DEFAULT NULL,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY `uq_author_tag` (`author_id`, `tag_no`),
  KEY `idx_animals_author_user` (`author_id`, `user_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 14. Animal Events Table (Breeding, medical, and calving lifecycle)
CREATE TABLE IF NOT EXISTS `animal_events` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `animal_id` INT NOT NULL,
  `author_id` VARCHAR(50) NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `event_type` ENUM('HEAT','INSEMINATION','PREGNANCY_CHECK','CALVING','VACCINATION','DEWORMING','DRY_OFF','VET_VISIT','OTHER') NOT NULL,
  `due_date` DATE NOT NULL,
  `done_date` DATE NULL DEFAULT NULL,
  `status` ENUM('PLANNED','DONE','SKIPPED') DEFAULT 'PLANNED',
  `notes` VARCHAR(255) DEFAULT NULL,
  `notified_at` TIMESTAMP NULL DEFAULT NULL,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  KEY `idx_animal_events_lookup` (`author_id`, `user_id`, `status`, `due_date`),
  KEY `idx_animal_events_animal` (`animal_id`),
  CONSTRAINT `fk_animal_events_animal` FOREIGN KEY (`animal_id`) REFERENCES `animals`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 15. Notifications Table
CREATE TABLE IF NOT EXISTS `notifications` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `type` VARCHAR(50) DEFAULT 'info',
  `title` VARCHAR(150) NOT NULL,
  `body` TEXT NOT NULL,
  `link` VARCHAR(255) DEFAULT NULL,
  `is_read` TINYINT DEFAULT 0,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  KEY `idx_notifications_user` (`author_id`, `user_id`, `is_read`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 16. Insight Cache Table
CREATE TABLE IF NOT EXISTS `insight_cache` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `cache_date` DATE NOT NULL,
  `payload` JSON NOT NULL,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY `uq_insight_cache` (`author_id`, `user_id`, `cache_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 17. Weather Cache Table
CREATE TABLE IF NOT EXISTS `weather_cache` (
  `author_id` VARCHAR(50) PRIMARY KEY,
  `fetched_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `payload` JSON NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 18. Heat Alert Log Table
CREATE TABLE IF NOT EXISTS `heat_alert_log` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `alert_date` DATE NOT NULL,
  `level` VARCHAR(20) NOT NULL,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY `uq_heat_alert_author_date` (`author_id`, `alert_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 19. KYC Reveal Audit Log Table
CREATE TABLE IF NOT EXISTS `kyc_reveal_log` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `revealed_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  `ip` VARCHAR(45) NOT NULL,
  KEY `idx_kyc_reveal` (`author_id`, `user_id`, `revealed_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 20. Analyzer Profiles Table
CREATE TABLE IF NOT EXISTS `analyzer_profiles` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `name` VARCHAR(80) NOT NULL,
  `baud_rate` INT DEFAULT 9600,
  `data_bits` TINYINT DEFAULT 8,
  `parity` ENUM('none','even','odd') DEFAULT 'none',
  `stop_bits` TINYINT DEFAULT 1,
  `flow_control` ENUM('none','hardware') DEFAULT 'none',
  `line_ending` ENUM('LF','CRLF','CR') DEFAULT 'LF',
  `line_pattern` VARCHAR(300) NOT NULL,
  `is_active` TINYINT DEFAULT 0,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  KEY `idx_analyzer_profiles_author` (`author_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 21. Analyzer Readings Table
CREATE TABLE IF NOT EXISTS `analyzer_readings` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `profile_id` INT NULL,
  `received_at` DATETIME(3) NOT NULL,
  `raw_line` VARCHAR(300) NOT NULL,
  `parsed` JSON NULL,
  `status` ENUM('PENDING','USED','EXPIRED','REJECTED') DEFAULT 'PENDING',
  `reject_reason` VARCHAR(120) NULL,
  `used_record_id` INT NULL,
  KEY `idx_analyzer_readings_lookup` (`author_id`, `status`, `received_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 22. Payouts Table (Member payday payouts & bank disbursements)
CREATE TABLE IF NOT EXISTS `payouts` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `author_id` VARCHAR(50) NOT NULL,
  `user_id` VARCHAR(50) NOT NULL,
  `date` DATE NOT NULL,
  `amount` DECIMAL(10,2) NOT NULL,
  `payment_mode` VARCHAR(50) DEFAULT 'CASH',
  `reference_no` VARCHAR(100) DEFAULT NULL,
  `notes` VARCHAR(255) DEFAULT NULL,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  KEY `idx_payouts_author_user_date` (`author_id`, `user_id`, `date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- 23. Supply Certificates Table (Verifiable QR Supply Certificates)
CREATE TABLE IF NOT EXISTS `supply_certificates` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `cert_code` VARCHAR(32) NOT NULL,
  `author_id` VARCHAR(20) NOT NULL,
  `user_id` VARCHAR(20) NOT NULL,
  `period_from` DATE NOT NULL,
  `period_to` DATE NOT NULL,
  `total_litres` DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  `avg_fat` DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  `avg_snf` DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  `total_earnings` DECIMAL(12,2) NOT NULL DEFAULT 0.00,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY `idx_cert_code` (`cert_code`),
  KEY `idx_cert_author_user` (`author_id`, `user_id`),
  FOREIGN KEY (`author_id`) REFERENCES `authors`(`author_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

SET FOREIGN_KEY_CHECKS = 1;
