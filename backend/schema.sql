CREATE DATABASE IF NOT EXISTS job_platform
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE job_platform;

SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS application_status_history;
DROP TABLE IF EXISTS course_recommendations;
DROP TABLE IF EXISTS match_cache;
DROP TABLE IF EXISTS skill_gaps;
DROP TABLE IF EXISTS applications;
DROP TABLE IF EXISTS job_listings;
DROP TABLE IF EXISTS resumes;
DROP TABLE IF EXISTS recruiters;
DROP TABLE IF EXISTS candidates;
DROP TABLE IF EXISTS users;

SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE users (
  id CHAR(36) NOT NULL,
  email VARCHAR(255) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('CANDIDATE', 'RECRUITER') NOT NULL,
  profile_picture_path VARCHAR(500),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE candidates (
  user_id CHAR(36) NOT NULL,
  first_name VARCHAR(100) NOT NULL,
  last_name VARCHAR(100) NOT NULL,
  city VARCHAR(120),
  professional_title VARCHAR(160),
  default_resume_id CHAR(36),
  PRIMARY KEY (user_id),
  CONSTRAINT fk_candidates_user
    FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE recruiters (
  user_id CHAR(36) NOT NULL,
  company_name VARCHAR(180) NOT NULL,
  industry VARCHAR(120),
  company_description TEXT,
  PRIMARY KEY (user_id),
  CONSTRAINT fk_recruiters_user
    FOREIGN KEY (user_id) REFERENCES users (id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE resumes (
  id CHAR(36) NOT NULL,
  candidate_id CHAR(36) NOT NULL,
  file_path VARCHAR(500) NOT NULL,
  file_name VARCHAR(255) NOT NULL,
  extracted_text LONGTEXT,
  parsed_skills JSON,
  semantic_vector JSON,
  is_processed BOOLEAN NOT NULL DEFAULT FALSE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_resumes_candidate_id (candidate_id),
  CONSTRAINT fk_resumes_candidate
    FOREIGN KEY (candidate_id) REFERENCES candidates (user_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

ALTER TABLE candidates
  ADD CONSTRAINT fk_candidates_default_resume
    FOREIGN KEY (default_resume_id) REFERENCES resumes (id)
    ON DELETE SET NULL;

CREATE TABLE job_listings (
  id CHAR(36) NOT NULL,
  recruiter_id CHAR(36) NOT NULL,
  title VARCHAR(180) NOT NULL,
  description LONGTEXT NOT NULL,
  location VARCHAR(120),
  work_mode ENUM('REMOTE', 'HYBRID', 'ON_SITE'),
  position_type ENUM('INTERNSHIP', 'FULL_TIME', 'PART_TIME'),
  required_skills JSON,
  semantic_vector JSON,
  deadline DATE,
  status ENUM('OPEN', 'CLOSED', 'DRAFT') NOT NULL DEFAULT 'DRAFT',
  is_processed BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_job_listings_recruiter_id (recruiter_id),
  KEY idx_job_listings_status (status),
  CONSTRAINT fk_job_listings_recruiter
    FOREIGN KEY (recruiter_id) REFERENCES recruiters (user_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE applications (
  id CHAR(36) NOT NULL,
  candidate_id CHAR(36) NOT NULL,
  resume_id CHAR(36) NOT NULL,
  job_id CHAR(36) NOT NULL,
  status ENUM('PENDING', 'REVIEWING', 'INTERVIEW', 'REJECTED', 'ACCEPTED') NOT NULL DEFAULT 'PENDING',
  match_score_at_apply DECIMAL(5,2),
  application_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_applications_candidate_job (candidate_id, job_id),
  UNIQUE KEY uq_applications_resume_job (resume_id, job_id),
  KEY idx_applications_candidate_id (candidate_id),
  KEY idx_applications_job_id (job_id),
  KEY idx_applications_status (status),
  CONSTRAINT fk_applications_candidate
    FOREIGN KEY (candidate_id) REFERENCES candidates (user_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_applications_resume
    FOREIGN KEY (resume_id) REFERENCES resumes (id)
    ON DELETE CASCADE,
  CONSTRAINT fk_applications_job
    FOREIGN KEY (job_id) REFERENCES job_listings (id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE skill_gaps (
  id CHAR(36) NOT NULL,
  application_id CHAR(36) NOT NULL,
  missing_skill_name VARCHAR(160) NOT NULL,
  PRIMARY KEY (id),
  KEY idx_skill_gaps_application_id (application_id),
  CONSTRAINT fk_skill_gaps_application
    FOREIGN KEY (application_id) REFERENCES applications (id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE match_cache (
  id CHAR(36) NOT NULL,
  resume_id CHAR(36) NOT NULL,
  job_id CHAR(36) NOT NULL,
  match_score DECIMAL(5,2) NOT NULL,
  skill_gap_json JSON,
  calculated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_match_cache_resume_job (resume_id, job_id),
  KEY idx_match_cache_job_id (job_id),
  CONSTRAINT fk_match_cache_resume
    FOREIGN KEY (resume_id) REFERENCES resumes (id)
    ON DELETE CASCADE,
  CONSTRAINT fk_match_cache_job
    FOREIGN KEY (job_id) REFERENCES job_listings (id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE course_recommendations (
  id CHAR(36) NOT NULL,
  skill_name VARCHAR(160) NOT NULL,
  source ENUM('RAPIDAPI', 'LOCAL') NOT NULL DEFAULT 'LOCAL',
  course_data JSON NOT NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_course_recommendations_skill_name (skill_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Not specified explicitly in the thesis roadmap tables, but retained for analytics/status history support.
CREATE TABLE application_status_history (
  id CHAR(36) NOT NULL,
  application_id CHAR(36) NOT NULL,
  old_status ENUM('PENDING', 'REVIEWING', 'INTERVIEW', 'REJECTED', 'ACCEPTED'),
  new_status ENUM('PENDING', 'REVIEWING', 'INTERVIEW', 'REJECTED', 'ACCEPTED') NOT NULL,
  changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_status_history_application_id (application_id),
  CONSTRAINT fk_status_history_application
    FOREIGN KEY (application_id) REFERENCES applications (id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
