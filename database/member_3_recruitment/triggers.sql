USE githire;
DELIMITER $$
DROP TRIGGER IF EXISTS trg_after_application_stage_update$$
CREATE TRIGGER trg_after_application_stage_update
AFTER UPDATE ON applications FOR EACH ROW
BEGIN
 IF OLD.current_stage <> NEW.current_stage THEN
  INSERT INTO stage_audit_log (app_id, old_stage, new_stage)
  VALUES (NEW.app_id, OLD.current_stage, NEW.current_stage);
 END IF;
END$$
DELIMITER ;

DELIMITER $$
CREATE TRIGGER trg_open_role_only
BEFORE INSERT ON applications FOR EACH ROW
BEGIN
 DECLARE role_status VARCHAR(10);
 SELECT status INTO role_status FROM job_requisitions WHERE req_id=NEW.req_id FOR SHARE;
 IF role_status IS NULL OR role_status <> 'Open' THEN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Applications require an open requisition';
 END IF;
END$$
DELIMITER ;
