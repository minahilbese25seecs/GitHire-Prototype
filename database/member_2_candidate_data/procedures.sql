USE githire;
DELIMITER $$
DROP PROCEDURE IF EXISTS sp_refresh_candidate_snapshot$$
-- p_repositories is transport JSON, not a JSON database column. Every persisted
-- repository, language, and evidence record is relational. The procedure owns
-- the entire transaction; callers must use a fresh connection without a transaction.
CREATE PROCEDURE sp_refresh_candidate_snapshot(
 IN p_username VARCHAR(39), IN p_name VARCHAR(255), IN p_bio TEXT,
 IN p_location VARCHAR(255), IN p_public_repos INT, IN p_followers INT,
 IN p_repositories LONGTEXT, OUT p_candidate_id INT
)
BEGIN
 DECLARE i INT DEFAULT 0;
 DECLARE j INT DEFAULT 0;
 DECLARE v_repo_id INT;
 DECLARE v_file_id INT;
 DECLARE v_repo JSON;
 DECLARE v_child JSON;
 DECLARE EXIT HANDLER FOR SQLEXCEPTION
 BEGIN
  ROLLBACK;
  RESIGNAL;
 END;
 START TRANSACTION;
 IF p_username IS NULL OR CHAR_LENGTH(TRIM(p_username)) = 0 THEN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='GitHub username is required';
 END IF;
 IF p_repositories IS NULL OR NOT JSON_VALID(p_repositories) THEN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Snapshot must be valid JSON';
 END IF;
 IF JSON_TYPE(CAST(p_repositories AS JSON)) <> 'ARRAY' THEN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Repositories must be an array';
 END IF;
 INSERT INTO candidates (github_username, display_name, bio, location, public_repos, followers, last_synced_at)
 VALUES (LOWER(TRIM(p_username)), p_name, p_bio, p_location, p_public_repos, p_followers, CURRENT_TIMESTAMP)
 ON DUPLICATE KEY UPDATE display_name=p_name, bio=p_bio, location=p_location,
  public_repos=p_public_repos, followers=p_followers, last_synced_at=CURRENT_TIMESTAMP;
 -- The upsert locks this candidate, serializing simultaneous refreshes.
 SELECT candidate_id INTO p_candidate_id FROM candidates WHERE github_username=LOWER(TRIM(p_username)) FOR UPDATE;
 DELETE FROM repositories WHERE candidate_id=p_candidate_id;
 WHILE i < JSON_LENGTH(p_repositories) DO
  SET v_repo=JSON_EXTRACT(p_repositories, CONCAT('$[',i,']'));
  INSERT INTO repositories (candidate_id, github_repo_id, repo_name, html_url, default_branch, stars_count, forks_count, last_pushed_at, created_at)
  VALUES (p_candidate_id,
   JSON_UNQUOTE(JSON_EXTRACT(v_repo,'$.github_repo_id')),
   JSON_UNQUOTE(JSON_EXTRACT(v_repo,'$.repo_name')),
   JSON_UNQUOTE(JSON_EXTRACT(v_repo,'$.html_url')),
   JSON_UNQUOTE(JSON_EXTRACT(v_repo,'$.default_branch')),
   JSON_EXTRACT(v_repo,'$.stars_count'), JSON_EXTRACT(v_repo,'$.forks_count'),
   CASE WHEN JSON_TYPE(JSON_EXTRACT(v_repo,'$.last_pushed_at'))='NULL' THEN NULL ELSE STR_TO_DATE(JSON_UNQUOTE(JSON_EXTRACT(v_repo,'$.last_pushed_at')),'%Y-%m-%d %H:%i:%s') END,
   CASE WHEN JSON_TYPE(JSON_EXTRACT(v_repo,'$.created_at'))='NULL' THEN NULL ELSE STR_TO_DATE(JSON_UNQUOTE(JSON_EXTRACT(v_repo,'$.created_at')),'%Y-%m-%d %H:%i:%s') END);
  SET v_repo_id=LAST_INSERT_ID();
  SET j=0;
  WHILE j < COALESCE(JSON_LENGTH(v_repo,'$.languages'),0) DO
   SET v_child=JSON_EXTRACT(v_repo,CONCAT('$.languages[',j,']'));
   INSERT INTO repo_languages (repo_id, language_name, byte_count)
   VALUES (v_repo_id,JSON_UNQUOTE(JSON_EXTRACT(v_child,'$.language_name')),JSON_EXTRACT(v_child,'$.byte_count'));
   SET j=j+1;
  END WHILE;
  SET j=0;
  WHILE j < COALESCE(JSON_LENGTH(v_repo,'$.evidence'),0) DO
   SET v_child=JSON_EXTRACT(v_repo,CONCAT('$.evidence[',j,']'));
   INSERT INTO evidence_files (repo_id,file_path,github_file_url)
   VALUES (v_repo_id,JSON_UNQUOTE(JSON_EXTRACT(v_child,'$.file_path')),
    JSON_UNQUOTE(JSON_EXTRACT(v_child,'$.github_file_url')))
   ON DUPLICATE KEY UPDATE file_id=LAST_INSERT_ID(file_id);
   SET v_file_id=LAST_INSERT_ID();
   INSERT INTO detected_evidence (file_id,skill_id,artifact_type)
   VALUES (v_file_id,JSON_EXTRACT(v_child,'$.skill_id'),JSON_UNQUOTE(JSON_EXTRACT(v_child,'$.artifact_type')));
   SET j=j+1;
  END WHILE;
  SET i=i+1;
 END WHILE;
 -- Scores depend on the old evidence. NULL forces a fresh calculation.
 UPDATE applications SET readiness_score=NULL WHERE candidate_id=p_candidate_id;
 COMMIT;
END$$
DELIMITER ;
