"""Stable data-access imports used by the application service layer."""
from database.member_1_accounts_jobs import recruiter_repo, requisition_repo
from database.member_2_candidate_data import candidate_repo
from database.member_3_recruitment import application_repo
from database.member_4_integration.connection import database_health
from database.member_3_recruitment import interview_repo