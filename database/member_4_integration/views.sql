USE githire;

CREATE OR REPLACE VIEW vw_candidate_language_summary AS
SELECT candidate_id, language_name, total_bytes,
 100.0 * total_bytes / NULLIF(SUM(total_bytes) OVER (PARTITION BY candidate_id),0) AS language_percentage
FROM (
 SELECT r.candidate_id, l.language_name, SUM(l.byte_count) AS total_bytes
 FROM repositories r JOIN repo_languages l ON l.repo_id=r.repo_id
 GROUP BY r.candidate_id,l.language_name
) language_totals;

-- COUNT DISTINCT avoids inflated matches from multiple files/repositories.
-- LEFT JOIN preserves applications with zero required skills or zero evidence.
CREATE OR REPLACE VIEW vw_requisition_evidence_matrix AS
SELECT a.app_id,a.candidate_id,a.req_id,
 COUNT(DISTINCT CASE WHEN rs.priority='Mandatory' THEN rs.skill_id END) AS mandatory_total,
 COUNT(DISTINCT CASE WHEN rs.priority='Preferred' THEN rs.skill_id END) AS preferred_total,
 COUNT(DISTINCT CASE WHEN rs.priority='Mandatory' AND e.evidence_id IS NOT NULL THEN rs.skill_id END) AS mandatory_matched,
 COUNT(DISTINCT CASE WHEN rs.priority='Preferred' AND e.evidence_id IS NOT NULL THEN rs.skill_id END) AS preferred_matched
FROM applications a
LEFT JOIN requisition_skills rs ON rs.req_id=a.req_id
LEFT JOIN repositories r ON r.candidate_id=a.candidate_id
LEFT JOIN evidence_files f ON f.repo_id=r.repo_id
LEFT JOIN detected_evidence e ON e.file_id=f.file_id AND e.skill_id=rs.skill_id
GROUP BY a.app_id,a.candidate_id,a.req_id;