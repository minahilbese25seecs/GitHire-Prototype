USE githire;

CREATE TABLE applications (
 app_id INT AUTO_INCREMENT PRIMARY KEY,
 candidate_id INT NOT NULL,
 req_id INT NOT NULL,
 current_stage ENUM('Sourced','Shortlisted','Technical Review','Interview','Hired','Rejected') NOT NULL DEFAULT 'Sourced',
 readiness_score DECIMAL(4,2) CHECK (readiness_score BETWEEN 0 AND 10),
 updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
 UNIQUE (candidate_id, req_id),
 CONSTRAINT fk_app_candidate FOREIGN KEY (candidate_id) REFERENCES candidates(candidate_id),
 CONSTRAINT fk_app_req FOREIGN KEY (req_id) REFERENCES job_requisitions(req_id),
 INDEX idx_app_req_stage (req_id, current_stage)
) ENGINE=InnoDB;

CREATE TABLE recruiter_notes (
 note_id INT AUTO_INCREMENT PRIMARY KEY,
 app_id INT NOT NULL,
 recruiter_id INT NOT NULL,
 note_text TEXT NOT NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_note_app FOREIGN KEY (app_id) REFERENCES applications(app_id) ON DELETE CASCADE,
 CONSTRAINT fk_note_recruiter FOREIGN KEY (recruiter_id) REFERENCES recruiters(recruiter_id),
 INDEX idx_note_app_date (app_id, created_at)
) ENGINE=InnoDB;

CREATE TABLE stage_audit_log (
 log_id INT AUTO_INCREMENT PRIMARY KEY,
 app_id INT NOT NULL,
 old_stage VARCHAR(50) NOT NULL,
 new_stage VARCHAR(50) NOT NULL,
 changed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_audit_app FOREIGN KEY (app_id) REFERENCES applications(app_id) ON DELETE CASCADE,
 INDEX idx_audit_app_date (app_id, changed_at)
) ENGINE=InnoDB;

CREATE TABLE ai_drafts (
 draft_id INT AUTO_INCREMENT PRIMARY KEY,
 app_id INT NOT NULL,
 candidate_summary TEXT,
 email_subject VARCHAR(255),
 email_body TEXT,
 generated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_draft_app FOREIGN KEY (app_id) REFERENCES applications(app_id) ON DELETE CASCADE,
 INDEX idx_draft_app_date (app_id, generated_at)
) ENGINE=InnoDB;
