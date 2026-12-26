USE githire;
DELIMITER $$
CREATE PROCEDURE sp_role_pipeline(IN p_owner INT, IN p_req INT)
SQL SECURITY INVOKER
BEGIN
 IF NOT EXISTS (SELECT 1 FROM job_requisitions WHERE recruiter_id=p_owner AND req_id=p_req) THEN
  SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Requisition unavailable';
 END IF;
 SELECT a.current_stage, COUNT(*) AS total,
        COUNT(a.readiness_score) AS scored, ROUND(AVG(a.readiness_score),2) AS average_readiness
 FROM applications a JOIN job_requisitions j ON j.req_id=a.req_id
 WHERE j.recruiter_id=p_owner AND j.req_id=p_req
 GROUP BY a.current_stage ORDER BY a.current_stage;
END$$
DELIMITER ;
