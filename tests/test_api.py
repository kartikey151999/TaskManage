import os
import tempfile
import unittest
from datetime import datetime, timedelta


class ApiSmokeTest(unittest.TestCase):
    def setUp(self):
        # Use a temporary file for the SQLite DB
        fd, path = tempfile.mkstemp(prefix="test_tasks_", suffix=".db")
        os.close(fd)
        os.environ["TASKS_DB"] = path

        # import the app after setting env var
        from app import app

        self.app = app.test_client()
        self.db_path = path

    def tearDown(self):
        try:
            os.remove(self.db_path)
        except Exception:
            pass

    def test_create_list_update_delete(self):
        # create
        r = self.app.post('/tasks', json={"title": "t1", "priority": 2})
        self.assertEqual(r.status_code, 201)
        data = r.get_json()
        tid = data['id']

        # list
        r = self.app.get('/tasks')
        self.assertEqual(r.status_code, 200)
        items = r.get_json()
        self.assertTrue(any(t['id'] == tid for t in items))

        # update
        r = self.app.put(f'/tasks/{tid}', json={"title": "t1-updated", "priority": 1})
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data['title'], 't1-updated')

        # complete
        r = self.app.post(f'/tasks/{tid}/complete', json={"completed": True})
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(data['status'], 'completed')

        # delete
        r = self.app.delete(f'/tasks/{tid}')
        self.assertEqual(r.status_code, 200)

        # ensure gone
        r = self.app.get(f'/tasks/{tid}')
        self.assertEqual(r.status_code, 404)

    def test_create_requires_title(self):
        r = self.app.post('/tasks', json={})
        self.assertEqual(r.status_code, 400)

    def test_invalid_priority(self):
        r = self.app.post('/tasks', json={"title": "x", "priority": 10})
        self.assertEqual(r.status_code, 400)

    def test_invalid_due_date(self):
        r = self.app.post('/tasks', json={"title": "x", "due_date": "not-a-date"})
        self.assertEqual(r.status_code, 400)

    def test_overdue_filter(self):
        # create one overdue (yesterday) and one future
        yesterday = (datetime.utcnow() - timedelta(days=1)).isoformat()
        future = (datetime.utcnow() + timedelta(days=10)).isoformat()
        r1 = self.app.post('/tasks', json={"title": "old", "due_date": yesterday})
        self.assertEqual(r1.status_code, 201)
        r2 = self.app.post('/tasks', json={"title": "new", "due_date": future})
        self.assertEqual(r2.status_code, 201)

        # overdue should return the old one
        r = self.app.get('/tasks', query_string={"overdue": "true"})
        self.assertEqual(r.status_code, 200)
        items = r.get_json()
        self.assertTrue(any(t['title'] == 'old' for t in items))
        self.assertFalse(any(t['title'] == 'new' for t in items))

    def test_mark_incomplete(self):
        r = self.app.post('/tasks', json={"title": "temp"})
        self.assertEqual(r.status_code, 201)
        tid = r.get_json()['id']

        # mark completed
        r = self.app.post(f'/tasks/{tid}/complete', json={"completed": True})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()['status'], 'completed')

        # mark pending
        r = self.app.post(f'/tasks/{tid}/complete', json={"completed": False})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()['status'], 'pending')


if __name__ == '__main__':
    unittest.main()
