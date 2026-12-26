USE githire;

CREATE TABLE recruiters (
 recruiter_id INT AUTO_INCREMENT PRIMARY KEY,
 full_name VARCHAR(150) NOT NULL,
 email VARCHAR(254) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL,
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE job_requisitions (
 req_id INT AUTO_INCREMENT PRIMARY KEY,
 recruiter_id INT NOT NULL,
 title VARCHAR(200) NOT NULL,
 role_track ENUM('Frontend','Backend','Full-Stack') NOT NULL,
 status ENUM('Open','Closed') NOT NULL DEFAULT 'Open',
 created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
 CONSTRAINT fk_req_recruiter FOREIGN KEY (recruiter_id) REFERENCES recruiters(recruiter_id),
 INDEX idx_req_owner_status (recruiter_id, status)
) ENGINE=InnoDB;

CREATE TABLE skills_catalog (
 skill_id INT AUTO_INCREMENT PRIMARY KEY,
 skill_name VARCHAR(100) NOT NULL UNIQUE,
 category ENUM('Language','Frontend','Backend','Database','Testing','DevOps') NOT NULL
) ENGINE=InnoDB;

CREATE TABLE requisition_skills (
 req_id INT NOT NULL,
 skill_id INT NOT NULL,
 priority ENUM('Mandatory','Preferred') NOT NULL,
 PRIMARY KEY (req_id, skill_id),
 CONSTRAINT fk_rs_req FOREIGN KEY (req_id) REFERENCES job_requisitions(req_id) ON DELETE CASCADE,
 CONSTRAINT fk_rs_skill FOREIGN KEY (skill_id) REFERENCES skills_catalog(skill_id)
) ENGINE=InnoDB;
