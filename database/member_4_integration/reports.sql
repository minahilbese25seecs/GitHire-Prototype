-- Q01. Workload by open role, including roles with no candidates.
SELECT j.req_id,j.title,r.full_name,COUNT(a.app_id) AS applicants,
 SUM(CASE WHEN a.current_stage='Interview' THEN 1 ELSE 0 END) AS interviews
FROM job_requisitions j JOIN recruiters r ON r.recruiter_id=j.recruiter_id
LEFT JOIN applications a ON a.req_id=j.req_id
WHERE j.status='Open' GROUP BY j.req_id,j.title,r.full_name ORDER BY applicants DESC,j.req_id;

-- Q02. Which mandatory skills are most in demand?
SELECT s.skill_name,COUNT(DISTINCT rs.req_id) AS open_roles
FROM skills_catalog s JOIN requisition_skills rs ON s.skill_id=rs.skill_id
JOIN job_requisitions j ON j.req_id=rs.req_id
WHERE j.status='Open' AND rs.priority='Mandatory'
GROUP BY s.skill_id,s.skill_name ORDER BY open_roles DESC,s.skill_name;

-- Q03. Leading languages by bytes per candidate, preserving ties.
SELECT c.github_username,v.language_name,v.language_percentage
FROM vw_candidate_language_summary v JOIN candidates c ON c.candidate_id=v.candidate_id
WHERE v.total_bytes=(SELECT MAX(x.total_bytes) FROM vw_candidate_language_summary x
 WHERE x.candidate_id=v.candidate_id);

-- Q04. Repositories with more stars than the sample average.
SELECT c.github_username,r.repo_name,r.stars_count
FROM repositories r JOIN candidates c ON r.candidate_id=c.candidate_id
WHERE r.stars_count>(SELECT AVG(stars_count) FROM repositories)
ORDER BY r.stars_count DESC;

-- Q05. Requirements with no evidence for this applicant.
SELECT a.app_id,j.title,c.github_username,s.skill_name
FROM applications a JOIN candidates c ON c.candidate_id=a.candidate_id
JOIN job_requisitions j ON j.req_id=a.req_id
JOIN requisition_skills rs ON rs.req_id=j.req_id JOIN skills_catalog s ON s.skill_id=rs.skill_id
WHERE rs.priority='Mandatory' AND NOT EXISTS (
 SELECT 1 FROM repositories r JOIN evidence_files f ON f.repo_id=r.repo_id
 JOIN detected_evidence e ON e.file_id=f.file_id
 WHERE r.candidate_id=a.candidate_id AND e.skill_id=rs.skill_id);

-- Q06. Candidates with evidence for every mandatory skill.
SELECT j.title,c.github_username,v.mandatory_matched,v.preferred_matched
FROM vw_requisition_evidence_matrix v JOIN candidates c ON c.candidate_id=v.candidate_id
JOIN job_requisitions j ON j.req_id=v.req_id
WHERE v.mandatory_total>0 AND v.mandatory_matched=v.mandatory_total;

-- Q07. Breadth of evidence across files and skills.
SELECT c.github_username,COUNT(DISTINCT f.file_id) AS files_seen,COUNT(DISTINCT e.skill_id) AS skills_seen
FROM candidates c JOIN repositories r ON r.candidate_id=c.candidate_id
JOIN evidence_files f ON f.repo_id=r.repo_id JOIN detected_evidence e ON e.file_id=f.file_id
GROUP BY c.candidate_id,c.github_username HAVING COUNT(DISTINCT e.skill_id)>=2;

-- Q08. Latest transition by sequence, even if timestamps are equal.
SELECT a.app_id,j.title,l.old_stage,l.new_stage,l.changed_at
FROM applications a JOIN job_requisitions j ON j.req_id=a.req_id
JOIN stage_audit_log l ON l.app_id=a.app_id
WHERE l.log_id=(SELECT MAX(x.log_id) FROM stage_audit_log x WHERE x.app_id=a.app_id);

-- Q09. Interview preparation by application.
SELECT a.app_id,c.github_username,COUNT(q.question_no) AS questions_ready,
 COUNT(DISTINCT q.repository) AS projects_covered
FROM applications a JOIN candidates c ON c.candidate_id=a.candidate_id
LEFT JOIN interview_questions q ON q.app_id=a.app_id WHERE a.current_stage='Interview'
GROUP BY a.app_id,c.github_username;

-- Q10. Candidates above the average for that role.
SELECT a.app_id,j.title,c.github_username,a.readiness_score
FROM applications a JOIN candidates c ON c.candidate_id=a.candidate_id
JOIN job_requisitions j ON j.req_id=a.req_id
WHERE a.readiness_score>(SELECT AVG(b.readiness_score) FROM applications b WHERE b.req_id=a.req_id);

-- Q11. Applications without a follow-up note or draft.
SELECT a.app_id,j.title,c.github_username FROM applications a
JOIN job_requisitions j ON j.req_id=a.req_id JOIN candidates c ON c.candidate_id=a.candidate_id
WHERE a.current_stage<>'Rejected' AND NOT EXISTS (SELECT 1 FROM recruiter_notes n WHERE n.app_id=a.app_id)
AND NOT EXISTS (SELECT 1 FROM ai_drafts d WHERE d.app_id=a.app_id);

-- Q12. Outreach coverage without multiplying drafts by note count.
SELECT j.title,COUNT(DISTINCT a.app_id) AS applicants,COUNT(DISTINCT d.app_id) AS with_drafts,
 COUNT(DISTINCT n.app_id) AS with_notes
FROM job_requisitions j LEFT JOIN applications a ON a.req_id=j.req_id
LEFT JOIN ai_drafts d ON d.app_id=a.app_id LEFT JOIN recruiter_notes n ON n.app_id=a.app_id
GROUP BY j.req_id,j.title;