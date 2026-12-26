USE githire;

CREATE TABLE candidates (
 candidate_id INT AUTO_INCREMENT PRIMARY KEY,
 github_username VARCHAR(39) NOT NULL UNIQUE,
 display_name VARCHAR(255),
 bio TEXT,
 location VARCHAR(255),
 public_repos INT NOT NULL DEFAULT 0 CHECK (public_repos >= 0),
 followers INT NOT NULL DEFAULT 0 CHECK (followers >= 0),
 last_synced_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE repositories (
 repo_id INT AUTO_INCREMENT PRIMARY KEY,
 candidate_id INT NOT NULL,
 github_repo_id BIGINT NOT NULL CHECK (github_repo_id > 0),
 repo_name VARCHAR(255) NOT NULL,
 html_url VARCHAR(2048) NOT NULL,
 default_branch VARCHAR(255) NOT NULL DEFAULT 'main',
 stars_count INT NOT NULL DEFAULT 0 CHECK (stars_count >= 0),
 forks_count INT NOT NULL DEFAULT 0 CHECK (forks_count >= 0),
 last_pushed_at DATETIME,
 created_at DATETIME,
 UNIQUE KEY uq_repo_github_id (github_repo_id),
 CONSTRAINT fk_repo_candidate FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id) ON DELETE CASCADE,
 INDEX idx_repo_candidate_pushed (candidate_id, last_pushed_at)
) ENGINE=InnoDB;

CREATE TABLE repo_languages (
 repo_id INT NOT NULL,
 language_name VARCHAR(100) NOT NULL,
 byte_count BIGINT NOT NULL CHECK (byte_count >= 0),
 PRIMARY KEY (repo_id, language_name),
 CONSTRAINT fk_lang_repo FOREIGN KEY (repo_id) REFERENCES repositories(repo_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE evidence_files (
 file_id INT AUTO_INCREMENT PRIMARY KEY,
 repo_id INT NOT NULL,
 file_path VARCHAR(2048) COLLATE utf8mb4_bin NOT NULL,
 github_file_url VARCHAR(4096) NOT NULL,
 path_digest BINARY(32) GENERATED ALWAYS AS (UNHEX(SHA2(file_path,256))) STORED,
 UNIQUE KEY uq_repo_file (repo_id,path_digest),
 CONSTRAINT fk_file_repo FOREIGN KEY (repo_id) REFERENCES repositories(repo_id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE detected_evidence (
 evidence_id INT AUTO_INCREMENT PRIMARY KEY,
 file_id INT NOT NULL,
 skill_id INT NOT NULL,
 artifact_type ENUM('Manifest','Route','Component','Test','Config') NOT NULL,
 CONSTRAINT fk_evidence_file FOREIGN KEY (file_id) REFERENCES evidence_files(file_id) ON DELETE CASCADE,
 CONSTRAINT fk_evidence_skill FOREIGN KEY (skill_id) REFERENCES skills_catalog(skill_id),
 UNIQUE KEY uq_detection (file_id,skill_id,artifact_type)
) ENGINE=InnoDB;
