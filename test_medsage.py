import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import pymupdf
from fastapi.testclient import TestClient
from app.main import app
from app import knowledge

class Smoke(unittest.TestCase):
    def test_workflow(self):
        with tempfile.TemporaryDirectory() as t, patch.object(knowledge,'DB',Path(t)/'test.sqlite3'):
            client=TestClient(app)
            self.assertEqual(client.get('/').status_code,200)
            self.assertEqual(client.get('/static/app.js').status_code,200)
            doc=pymupdf.open();page=doc.new_page();page.insert_text((50,50),'Blood pressure is the force of blood against artery walls. This is a synthetic test reference.');raw=doc.tobytes();doc.close()
            result=client.post('/api/upload',files={'file':('test.pdf',raw,'application/pdf')})
            self.assertEqual(result.status_code,200,result.text)
            self.assertEqual(knowledge.retrieve('blood pressure')[0]['page'],1)
            response=MagicMock();response.json.return_value={'message':{'content':'Blood pressure is the force against artery walls. [1]'}}
            with patch('app.agent.httpx.Client') as factory:
                factory.return_value.__enter__.return_value.post.return_value=response
                r=client.post('/api/chat',data={'question':'What is blood pressure?','session':'test-session'})
                self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(r.json()['sources'][0]['title'],'test.pdf')
                self.assertIn('[1]',r.json()['answer'])
            self.assertEqual(len(client.get('/api/history/test-session').json()),2)
            self.assertEqual(client.post('/api/upload',files={'file':('bad.pdf',b'not PDF','application/pdf')}).status_code,400)

if __name__=='__main__': unittest.main()
