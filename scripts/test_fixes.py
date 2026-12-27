import sys
import unittest
from io import BytesIO

sys.path.append('backend')
from app import app

class TestFarmerReportAndReceipt(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_weekly_report_as_farmer(self):
        with self.client.session_transaction() as sess:
            sess['role'] = 'farmer'
            sess['user_id'] = '1001'
            sess['author_id'] = '8371834D'

        res = self.client.post('/weekly_report', json={
            'from_date': '2026-10-10',
            'to_date': '2026-10-28'
        })
        print('weekly_report status:', res.status_code)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        print('weekly_report data length:', len(data))
        self.assertTrue(isinstance(data, list))
        self.assertGreater(len(data), 0)

    def test_weekly_feed_report_as_farmer(self):
        with self.client.session_transaction() as sess:
            sess['role'] = 'farmer'
            sess['user_id'] = '1001'
            sess['author_id'] = '8371834D'

        res = self.client.post('/weekly_feed_report', json={
            'from_date': '2026-10-10',
            'to_date': '2026-10-28'
        })
        print('weekly_feed_report status:', res.status_code)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        print('weekly_feed_report data length:', len(data))
        self.assertTrue(isinstance(data, list))

    def test_download_receipt_as_farmer(self):
        with self.client.session_transaction() as sess:
            sess['role'] = 'farmer'
            sess['user_id'] = '1001'
            sess['author_id'] = '8371834D'

        res = self.client.get('/download_receipt/252')
        print('download_receipt status:', res.status_code)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.content_type, 'application/pdf')
        self.assertTrue(res.data.startswith(b'%PDF'))
        print('PDF length bytes:', len(res.data))

if __name__ == '__main__':
    unittest.main()
