-- Only via the isolated demo runner on a fresh schema with the original skill IDs.
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (1, 'gh-demo-lina', 'Lina', 'Backend developer building clinic-booking', 1, 7);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (1, 1, 90000000001, 'clinic-booking', 'https://github.com/gh-demo-lina/clinic-booking', 1, 1, '2026-12-11 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (1, 'Python', 5100);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (1, 'HTML', 200);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (1, 1, 'app/routes.py', 'https://github.com/gh-demo-lina/clinic-booking/blob/main/app/routes.py');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (1, 1, 'Route');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (1, 16, 'Route');
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (2, 'gh-demo-faris', 'Faris', 'Frontend developer building parcel-tracker', 1, 14);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (2, 2, 90000000002, 'parcel-tracker', 'https://github.com/gh-demo-faris/parcel-tracker', 4, 2, '2026-12-12 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (2, 'JavaScript', 10200);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (2, 'CSS', 400);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (2, 2, 'src/Tracking.jsx', 'https://github.com/gh-demo-faris/parcel-tracker/blob/main/src/Tracking.jsx');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (2, 2, 'Component');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (2, 11, 'Component');
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (3, 'gh-demo-noor', 'Noor', 'Backend developer building library-loans', 1, 21);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (3, 3, 90000000003, 'library-loans', 'https://github.com/gh-demo-noor/library-loans', 9, 0, '2026-12-13 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (3, 'Java', 15300);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (3, 'HTML', 600);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (3, 3, 'src/Loan.java', 'https://github.com/gh-demo-noor/library-loans/blob/main/src/Loan.java');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (3, 4, 'Route');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (3, 20, 'Route');
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (4, 'gh-demo-taha', 'Taha', 'Frontend developer building invoice-desk', 1, 28);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (4, 4, 90000000004, 'invoice-desk', 'https://github.com/gh-demo-taha/invoice-desk', 16, 1, '2026-12-14 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (4, 'TypeScript', 20400);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (4, 'CSS', 800);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (4, 4, 'src/invoice.ts', 'https://github.com/gh-demo-taha/invoice-desk/blob/main/src/invoice.ts');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (4, 3, 'Component');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (4, 14, 'Component');
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (5, 'gh-demo-maya', 'Maya', 'Frontend developer building campus-map', 1, 35);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (5, 5, 90000000005, 'campus-map', 'https://github.com/gh-demo-maya/campus-map', 25, 2, '2026-12-15 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (5, 'JavaScript', 25500);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (5, 'CSS', 1000);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (5, 5, 'src/Map.vue', 'https://github.com/gh-demo-maya/campus-map/blob/main/src/Map.vue');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (5, 2, 'Component');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (5, 13, 'Component');
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (6, 'gh-demo-zain', 'Zain', 'Full-Stack developer building event-tickets', 1, 42);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (6, 6, 90000000006, 'event-tickets', 'https://github.com/gh-demo-zain/event-tickets', 36, 0, '2026-12-16 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (6, 'Python', 30600);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (6, 'CSS', 1200);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (6, 6, 'events/views.py', 'https://github.com/gh-demo-zain/event-tickets/blob/main/events/views.py');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (6, 1, 'Route');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (6, 17, 'Route');
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (7, 'gh-demo-iqra', 'Iqra', 'Backend developer building stock-ledger', 1, 49);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (7, 7, 90000000007, 'stock-ledger', 'https://github.com/gh-demo-iqra/stock-ledger', 49, 1, '2026-12-17 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (7, 'PHP', 35700);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (7, 'HTML', 1400);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (7, 7, 'api/stock.php', 'https://github.com/gh-demo-iqra/stock-ledger/blob/main/api/stock.php');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (7, 5, 'Route');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (7, 21, 'Route');
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (8, 'gh-demo-saad', 'Saad', 'Backend developer building weather-feed', 1, 56);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (8, 8, 90000000008, 'weather-feed', 'https://github.com/gh-demo-saad/weather-feed', 64, 2, '2026-12-18 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (8, 'Go', 40800);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (8, 'HTML', 1600);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (8, 8, 'api/feed.go', 'https://github.com/gh-demo-saad/weather-feed/blob/main/api/feed.go');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (8, 6, 'Route');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (8, 29, 'Route');
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (9, 'gh-demo-hira', 'Hira', 'Full-Stack developer building course-portal', 1, 63);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (9, 9, 90000000009, 'course-portal', 'https://github.com/gh-demo-hira/course-portal', 81, 0, '2026-12-19 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (9, 'TypeScript', 45900);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (9, 'CSS', 1800);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (9, 9, 'app/course.tsx', 'https://github.com/gh-demo-hira/course-portal/blob/main/app/course.tsx');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (9, 3, 'Component');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (9, 12, 'Component');
INSERT INTO candidates (candidate_id,github_username,display_name,bio,public_repos,followers) VALUES (10, 'gh-demo-ali', 'Ali', 'Backend developer building bus-schedule', 1, 70);
INSERT INTO repositories (repo_id,candidate_id,github_repo_id,repo_name,html_url,stars_count,forks_count,last_pushed_at,created_at) VALUES (10, 10, 90000000010, 'bus-schedule', 'https://github.com/gh-demo-ali/bus-schedule', 100, 1, '2026-12-20 12:00:00', '2026-04-01 10:00:00');
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (10, 'Python', 51000);
INSERT INTO repo_languages (repo_id,language_name,byte_count) VALUES (10, 'HTML', 2000);
INSERT INTO evidence_files (file_id,repo_id,file_path,github_file_url) VALUES (10, 10, 'api/trips.py', 'https://github.com/gh-demo-ali/bus-schedule/blob/main/api/trips.py');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (10, 1, 'Route');
INSERT INTO detected_evidence (file_id,skill_id,artifact_type) VALUES (10, 18, 'Route');

-- TEAM DATA BEGIN

-- Lina / clinic-booking
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (1,'tests/scenarios_1.py','https://github.com/gh-demo-lina/clinic-booking/blob/main/tests/scenarios_1.py');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,27,'Test');

-- Faris / parcel-tracker
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (2,'tests/scenarios_2.js','https://github.com/gh-demo-faris/parcel-tracker/blob/main/tests/scenarios_2.js');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,28,'Test');

-- Noor / library-loans
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (3,'tests/scenarios_3.java','https://github.com/gh-demo-noor/library-loans/blob/main/tests/scenarios_3.java');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');

-- Taha / invoice-desk
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (4,'tests/scenarios_4.ts','https://github.com/gh-demo-taha/invoice-desk/blob/main/tests/scenarios_4.ts');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,28,'Test');

-- Maya / campus-map
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (5,'tests/scenarios_5.js','https://github.com/gh-demo-maya/campus-map/blob/main/tests/scenarios_5.js');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,28,'Test');

-- Zain / event-tickets
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (6,'tests/scenarios_6.py','https://github.com/gh-demo-zain/event-tickets/blob/main/tests/scenarios_6.py');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,27,'Test');

-- Iqra / stock-ledger
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (7,'tests/scenarios_7.php','https://github.com/gh-demo-iqra/stock-ledger/blob/main/tests/scenarios_7.php');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');

-- Saad / weather-feed
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (8,'tests/scenarios_8.go','https://github.com/gh-demo-saad/weather-feed/blob/main/tests/scenarios_8.go');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');

-- Hira / course-portal
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (9,'tests/scenarios_9.ts','https://github.com/gh-demo-hira/course-portal/blob/main/tests/scenarios_9.ts');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,28,'Test');

-- Ali / bus-schedule
INSERT INTO evidence_files(repo_id,file_path,github_file_url) VALUES (10,'tests/scenarios_10.py','https://github.com/gh-demo-ali/bus-schedule/blob/main/tests/scenarios_10.py');
SET @test_file = LAST_INSERT_ID();
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,26,'Test');
INSERT INTO detected_evidence(file_id,skill_id,artifact_type) VALUES (@test_file,27,'Test');
