-- ==============================================================
-- Milk Hub - Legal, Privacy & Compliance Module Migration
-- Nexafo Tech Private Limited (India)
-- Compatible with MySQL 8.0 (InnoDB, utf8mb4)
-- Does NOT modify or drop any existing Milk Hub tables or rows.
-- ==============================================================

CREATE TABLE IF NOT EXISTS `legal_policies` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `policy_type` VARCHAR(40) NOT NULL,
  `version` VARCHAR(32) NOT NULL,
  `title` VARCHAR(200) NOT NULL,
  `content` LONGTEXT NOT NULL,
  `effective_date` DATE NOT NULL,
  `published` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_policy_type_version` (`policy_type`, `version`),
  KEY `idx_policy_published` (`policy_type`, `published`, `effective_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Append-only historical acceptance records (never silently overwrite/delete)
CREATE TABLE IF NOT EXISTS `legal_acceptances` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` VARCHAR(64) NOT NULL,
  `user_role` VARCHAR(20) NOT NULL DEFAULT 'farmer',
  `centre_id` VARCHAR(20) DEFAULT NULL,
  `policy_type` VARCHAR(40) NOT NULL,
  `policy_version` VARCHAR(32) NOT NULL,
  `ip_address` VARCHAR(64) DEFAULT NULL,
  `accepted_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_acceptances_user` (`user_id`, `policy_type`),
  KEY `idx_acceptances_centre` (`centre_id`, `accepted_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Separate, specific, affirmative, withdrawable privacy consents
CREATE TABLE IF NOT EXISTS `privacy_consents` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` VARCHAR(64) NOT NULL,
  `user_role` VARCHAR(20) NOT NULL DEFAULT 'farmer',
  `centre_id` VARCHAR(20) DEFAULT NULL,
  `consent_type` VARCHAR(64) NOT NULL,
  `purpose` VARCHAR(255) NOT NULL,
  `policy_version` VARCHAR(32) NOT NULL,
  `consent_status` ENUM('GRANTED', 'WITHDRAWN') NOT NULL DEFAULT 'GRANTED',
  `consent_timestamp` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `withdrawn_at` TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_consents_user_type` (`user_id`, `consent_type`, `consent_status`),
  KEY `idx_consents_centre` (`centre_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Individual privacy requests (access, correction, erasure, grievance)
CREATE TABLE IF NOT EXISTS `privacy_requests` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` VARCHAR(64) NOT NULL,
  `user_role` VARCHAR(20) NOT NULL DEFAULT 'farmer',
  `centre_id` VARCHAR(20) DEFAULT NULL,
  `request_type` ENUM('ACCESS', 'CORRECTION', 'ERASURE', 'GRIEVANCE', 'EXPORT') NOT NULL,
  `details` VARCHAR(1000) DEFAULT NULL,
  `request_status` ENUM('PENDING', 'IN_PROGRESS', 'COMPLETED', 'REJECTED') NOT NULL DEFAULT 'PENDING',
  `resolution_note` VARCHAR(1000) DEFAULT NULL,
  `request_date` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `completed_at` TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_privacy_req_centre` (`centre_id`, `request_status`),
  KEY `idx_privacy_req_user` (`user_id`, `request_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Dairy-centre account closure & 90-day retention tracking
CREATE TABLE IF NOT EXISTS `account_closure_requests` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `centre_id` VARCHAR(20) NOT NULL,
  `requested_by` VARCHAR(64) NOT NULL,
  `reason` VARCHAR(500) DEFAULT NULL,
  `request_date` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `closure_date` DATE NOT NULL,
  `retention_deadline` DATE NOT NULL,
  `deletion_status` ENUM('PENDING_EXPORT', 'RESTRICTED_RETENTION', 'ELIGIBLE_FOR_DELETION', 'COMPLETED') NOT NULL DEFAULT 'RESTRICTED_RETENTION',
  `deletion_notes` VARCHAR(1000) DEFAULT NULL,
  `completed_at` TIMESTAMP NULL DEFAULT NULL,
  PRIMARY KEY (`id`),
  KEY `idx_closure_centre` (`centre_id`, `deletion_status`),
  KEY `idx_closure_deadline` (`retention_deadline`, `deletion_status`),
  CONSTRAINT `fk_closure_author` FOREIGN KEY (`centre_id`) REFERENCES `authors` (`author_id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
