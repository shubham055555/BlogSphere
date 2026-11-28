import os
os.environ['DATABASE_URL']='sqlite:///:memory:'
from app import app, db

def test_workflow():
 with app.test_client() as c:
  assert c.get('/').status_code==302
  c.get('/register')
  with c.session_transaction() as s: token=s['csrf']
  assert c.post('/register',data=dict(csrf=token,name='Writer',email='writer@example.com',password='password123')).status_code==302
  c.get('/')
  with c.session_transaction() as s: token=s['csrf']
  headers={'X-CSRF-Token':token}
  r=c.post('/api/posts',json=dict(title='Hello',body='Story',category='Tech',published=True),headers=headers)
  assert r.status_code==201
  id=r.json['id']; assert c.get(f'/api/posts/{id}').json['title']=='Hello'
  assert c.put(f'/api/posts/{id}',json=dict(title='Edited',body='New',category='Tech',published=True),headers=headers).status_code==200
  assert c.delete(f'/api/posts/{id}',headers=headers).status_code==204
  assert c.get(f'/api/posts/{id}').status_code==404
