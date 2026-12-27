CREATE TABLE IF NOT EXISTS interview_questions (
 app_id INT NOT NULL,
 question_no TINYINT UNSIGNED NOT NULL CHECK (question_no BETWEEN 1 AND 8),
 repository VARCHAR(255) NOT NULL,
 question TEXT NOT NULL,
 expected_answer TEXT NOT NULL,
 PRIMARY KEY (app_id, question_no),
 CONSTRAINT fk_interview_app FOREIGN KEY (app_id) REFERENCES applications(app_id) ON DELETE CASCADE
) ENGINE=InnoDB;
