-- Compare a disabled composite index, the optimizer choice and a forced diagnostic.
EXPLAIN SELECT app_id,readiness_score FROM applications IGNORE INDEX (idx_app_req_stage) WHERE req_id=1 AND current_stage='Interview';
EXPLAIN SELECT app_id,readiness_score FROM applications WHERE req_id=1 AND current_stage='Interview';
EXPLAIN SELECT app_id,readiness_score FROM applications FORCE INDEX (idx_app_req_stage) WHERE req_id=1 AND current_stage='Interview';
EXPLAIN SELECT repo_name FROM repositories IGNORE INDEX (idx_repo_candidate_pushed) WHERE candidate_id=1 ORDER BY last_pushed_at DESC LIMIT 5;
EXPLAIN SELECT repo_name FROM repositories WHERE candidate_id=1 ORDER BY last_pushed_at DESC LIMIT 5;