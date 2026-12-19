import unittest
from unittest.mock import patch, Mock
from tempfile import TemporaryDirectory
from pathlib import Path
from application.services.local_workspace import LocalWorkspace
from application.services.local_store import Store
from application.services.recruitment_service import Workspace, analyze_snapshot

class PreviewTests(unittest.TestCase):
    def snapshot(self):
        return {'profile':{'github_username':'someone','display_name':'Someone','public_repos':0,'followers':0},'repositories':[]}

    def test_local_preview_is_read_only_and_save_is_explicit(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/'workspace.json'
            ws=LocalWorkspace({'recruiter_id':1},Store(path))
            with patch('application.services.local_workspace.GitHubClient') as client:
                client.return_value.scan.return_value=self.snapshot()
                preview=ws.preview('someone')
            self.assertFalse(path.exists())
            self.assertEqual(ws.candidates(),[])
            self.assertEqual(analyze_snapshot(preview)['profile']['github_username'],'someone')
            cid=ws.save_preview(preview)
            before=path.read_bytes()
            with patch('application.services.local_workspace.GitHubClient') as client:
                client.return_value.scan.return_value=self.snapshot()
                ws.preview('someone')
            self.assertEqual(before,path.read_bytes())
            self.assertEqual(ws.save_preview(preview),cid)
            self.assertEqual(len(ws.candidates()),1)
            self.assertEqual(ws.applications(),[])

    def test_mysql_preview_does_not_persist(self):
        with patch('application.services.recruitment_service.storage_backend',return_value='mysql'), patch('application.services.recruitment_service.GitHubClient') as client, patch('application.services.recruitment_service.candidate_repo',new=Mock()) as repo, patch.object(Workspace,'skills',return_value=[]):
            client.return_value.scan.return_value=self.snapshot()
            ws=Workspace({'recruiter_id':1})
            preview=ws.preview('someone')
            repo.refresh_snapshot.assert_not_called()
            ws.save_preview(preview)
            repo.refresh_snapshot.assert_called_once()

    def test_failed_scan_does_not_modify_existing_records(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/'workspace.json'
            ws=LocalWorkspace({'recruiter_id':1},Store(path))
            ws.save_preview(self.snapshot())
            before=path.read_bytes()
            with patch('application.services.local_workspace.GitHubClient') as client:
                client.return_value.scan.side_effect=RuntimeError('Network failed')
                with self.assertRaises(RuntimeError):ws.preview('someone')
            self.assertEqual(before,path.read_bytes())

if __name__=='__main__':unittest.main()
