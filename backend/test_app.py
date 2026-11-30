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


def test_missing_csrf_token():
    with app.test_client() as c:
        c.get('/register')
        response = c.post('/register', data={
            'name': 'Security Test',
            'email': 'security@example.com',
            'password': 'password123'
        })
        assert response.status_code == 400


def test_invalid_csrf_token():
    with app.test_client() as c:
        c.get('/register')
        response = c.post('/register', data={
            'csrf': 'invalid-token',
            'name': 'Security Test',
            'email': 'security@example.com',
            'password': 'password123'
        })
        assert response.status_code == 400


def test_unauthenticated_api():
    with app.test_client() as c:
        assert c.get('/api/posts').status_code == 401


def test_health_endpoint():
    with app.test_client() as c:
        response = c.get('/health')
        assert response.status_code == 200
        assert response.json['status'] == 'ok'


def test_metrics_endpoint():
    with app.test_client() as c:
        response = c.get('/metrics')
        assert response.status_code == 200
        assert b'blogsphere_http_requests' in response.data


def test_version_endpoint():
    with app.test_client() as c:
        response = c.get('/version')
        assert response.status_code == 200
        assert response.json['application'] == 'BlogSphere'


def test_security_headers():
    with app.test_client() as c:
        response = c.get('/login')
        assert response.headers['X-Frame-Options'] == 'DENY'
        assert response.headers['X-Content-Type-Options'] == 'nosniff'


def csrf_token(c):
    with c.session_transaction() as s:
        return s['csrf']


def register_user(c, email, name='Test Writer'):
    c.get('/register')
    response = c.post('/register', data={
        'csrf': csrf_token(c),
        'name': name,
        'email': email,
        'password': 'password123'
    })
    assert response.status_code == 302
    c.get('/')
    return csrf_token(c)


def test_login_logout():
    with app.test_client() as c:
        token = register_user(c, 'login-test@example.com')

        assert c.post('/logout', data={
            'csrf': token
        }).status_code == 302

        c.get('/login')

        assert c.post('/login', data={
            'csrf': csrf_token(c),
            'email': 'login-test@example.com',
            'password': 'wrong-password'
        }).status_code == 200

        assert c.post('/login', data={
            'csrf': csrf_token(c),
            'email': 'login-test@example.com',
            'password': 'password123'
        }).status_code == 302

        assert c.get('/').status_code == 200


def test_invalid_registration():
    with app.test_client() as c:
        c.get('/register')

        response = c.post('/register', data={
            'csrf': csrf_token(c),
            'name': '',
            'email': 'invalid',
            'password': '123'
        })

        assert response.status_code == 200
        assert b'Enter valid details' in response.data


def test_duplicate_registration():
    with app.test_client() as c:
        token = register_user(c, 'duplicate@example.com')
        c.post('/logout', data={'csrf': token})
        c.get('/register')

        response = c.post('/register', data={
            'csrf': csrf_token(c),
            'name': 'Duplicate User',
            'email': 'duplicate@example.com',
            'password': 'password123'
        })

        assert response.status_code == 200
        assert b'Email already registered' in response.data


def test_social_features():
    with app.test_client() as c:
        token = register_user(c, 'social@example.com')
        headers = {'X-CSRF-Token': token}

        response = c.post('/api/posts', json={
            'title': 'Social Test',
            'body': 'Testing social features',
            'category': 'Technology',
            'published': True
        }, headers=headers)

        assert response.status_code == 201
        post_id = response.json['id']

        assert c.get(f'/post/{post_id}').status_code == 200

        for kind in ('like', 'save'):
            for _ in range(2):
                assert c.post(
                    f'/reaction/{kind}/{post_id}',
                    data={'csrf': token}
                ).status_code == 302

        assert c.post(f'/comment/{post_id}', data={
            'csrf': token,
            'body': 'Excellent article'
        }).status_code == 302

        assert b'Excellent article' in c.get(
            f'/post/{post_id}'
        ).data

        for path in (
            '/library',
            '/library?tab=history',
            '/profile',
            '/stats',
            '/following'
        ):
            assert c.get(path).status_code == 200

        assert c.delete(
            f'/api/posts/{post_id}',
            headers=headers
        ).status_code == 204


def test_profile_settings():
    with app.test_client() as c:
        token = register_user(c, 'profile@example.com')

        assert c.get('/settings').status_code == 200

        response = c.post('/settings', data={
            'csrf': token,
            'name': 'Updated Writer',
            'bio': 'AI and DevOps enthusiast'
        })

        assert response.status_code == 302
        assert b'Updated Writer' in c.get('/profile').data


def test_invalid_post():
    with app.test_client() as c:
        token = register_user(c, 'invalid-post@example.com')

        response = c.post('/api/posts', json={
            'title': '',
            'body': '',
            'category': 'Tech'
        }, headers={'X-CSRF-Token': token})

        assert response.status_code == 400


def test_post_authorization():
    with app.test_client() as owner:
        token = register_user(owner, 'owner@example.com')

        response = owner.post('/api/posts', json={
            'title': 'Private Draft',
            'body': 'Private content',
            'category': 'Tech',
            'published': False
        }, headers={'X-CSRF-Token': token})

        assert response.status_code == 201
        post_id = response.json['id']

    with app.test_client() as visitor:
        token = register_user(visitor, 'visitor@example.com')
        headers = {'X-CSRF-Token': token}

        assert visitor.get(
            f'/api/posts/{post_id}'
        ).status_code == 403

        assert visitor.put(
            f'/api/posts/{post_id}',
            json={'title': 'Unauthorized edit'},
            headers=headers
        ).status_code == 403

        assert visitor.delete(
            f'/api/posts/{post_id}',
            headers=headers
        ).status_code == 403


def test_search_and_filters():
    with app.test_client() as c:
        register_user(c, 'search@example.com')

        for path in (
            '/?q=Technology',
            '/?category=Tech',
            '/?view=mine',
            '/?view=mine&tab=draft',
            '/?view=mine&tab=published',
            '/?tab=following'
        ):
            assert c.get(path).status_code == 200


def test_cover_image_workflow():
    with app.test_client() as c:
        token = register_user(c, 'cover-test@example.com')
        headers = {'X-CSRF-Token': token}
        image = 'https://example.com/cover.jpg'

        data = dict(
            title='Cover Image Test',
            body='Testing cover images',
            category='Technology',
            published=True,
            cover_image=image
        )

        response = c.post(
            '/api/posts', json=data, headers=headers
        )
        assert response.status_code == 201
        post_id = response.json['id']

        assert image.encode() in c.get('/').data
        assert image.encode() in c.get(
            f'/post/{post_id}'
        ).data

        data['cover_image'] = ''
        assert c.put(
            f'/api/posts/{post_id}',
            json=data, headers=headers
        ).status_code == 200

        assert image.encode() not in c.get(
            f'/post/{post_id}'
        ).data


def test_invalid_cover_image():
    with app.test_client() as c:
        token = register_user(c, 'invalid-cover@example.com')

        response = c.post('/api/posts', json=dict(
            title='Invalid Cover',
            body='Testing URL validation',
            category='Technology',
            published=True,
            cover_image='javascript:alert(1)'
        ), headers={'X-CSRF-Token': token})

        assert response.status_code == 400


def test_upload_not_configured(monkeypatch):
    monkeypatch.delenv('CLOUDINARY_URL', raising=False)

    with app.test_client() as c:
        token = register_user(c, 'upload-config@example.com')
        response = c.post('/api/upload-image',
                          headers={'X-CSRF-Token': token})
        assert response.status_code == 503


def test_upload_validation(monkeypatch):
    import io

    monkeypatch.setenv(
        'CLOUDINARY_URL',
        'cloudinary://123:fake@test'
    )

    with app.test_client() as c:
        token = register_user(c, 'upload-validation@example.com')
        headers = {'X-CSRF-Token': token}

        assert c.post(
            '/api/upload-image', headers=headers
        ).status_code == 400

        response = c.post(
            '/api/upload-image',
            data={'image': (io.BytesIO(b'text'), 'test.txt')},
            headers=headers
        )
        assert response.status_code == 400


def test_cloudinary_upload(monkeypatch):
    import io

    monkeypatch.setenv(
        'CLOUDINARY_URL',
        'cloudinary://123:fake@test'
    )

    import cloudinary.uploader

    image_url = 'https://example.com/uploaded.jpg'

    monkeypatch.setattr(
        cloudinary.uploader, 'upload',
        lambda *args, **kwargs: {'secure_url': image_url}
    )

    with app.test_client() as c:
        token = register_user(c, 'upload-success@example.com')

        response = c.post(
            '/api/upload-image',
            data={'image': (io.BytesIO(b'image'), 'test.jpg')},
            headers={'X-CSRF-Token': token}
        )

        assert response.status_code == 201
        assert response.json['url'] == image_url


def test_cloudinary_upload_failure(monkeypatch):
    import io

    monkeypatch.setenv(
        'CLOUDINARY_URL',
        'cloudinary://123:fake@test'
    )

    import cloudinary.uploader

    def fail(*args, **kwargs):
        raise RuntimeError('Simulated upload failure')

    monkeypatch.setattr(cloudinary.uploader, 'upload', fail)

    with app.test_client() as c:
        token = register_user(c, 'upload-failure@example.com')

        response = c.post(
            '/api/upload-image',
            data={'image': (io.BytesIO(b'image'), 'test.jpg')},
            headers={'X-CSRF-Token': token}
        )

        assert response.status_code == 502


def test_notes_repost_hide_notifications_and_local_upload(tmp_path, monkeypatch):
    import io
    import app as app_mod

    monkeypatch.setattr(app_mod, 'UPLOAD_DIR', tmp_path)

    with app.test_client() as author:
        token = register_user(author, 'medium-author@example.com', name='Author One')
        headers = {'X-CSRF-Token': token}

        # Private note -> promote to story draft
        assert author.get('/notes').status_code == 200
        assert author.post('/notes', data={
            'csrf': token,
            'title': 'Quick Idea',
            'body': 'Drafting **bold** thoughts\n\n## Subheading\n\n> Quote'
        }).status_code == 302

        assert author.get('/?view=mine&tab=notes').status_code == 200
        assert author.post('/notes/1/promote', data={'csrf': token}).status_code == 302

        # Local image upload
        up = author.post(
            '/api/upload-local-image',
            data={'image': (io.BytesIO(b'\xff\xd8\xff\xe0'), 'cover.jpg')},
            headers=headers
        )
        assert up.status_code == 201
        local_url = up.json['url']
        assert local_url.startswith('/static/uploads/')

        # Publish story with local cover image
        created = author.post('/api/posts', json={
            'title': 'Medium Story',
            'body': '## Heading\n\n**Hello** *world*',
            'category': 'Design',
            'published': True,
            'cover_image': local_url
        }, headers=headers)
        assert created.status_code == 201
        pid = created.json['id']
        detail_html = author.get(f'/post/{pid}').data
        assert b'<strong>Hello</strong>' in detail_html

    with app.test_client() as reader:
        rtoken = register_user(reader, 'medium-reader@example.com', name='Reader One')
        rheaders = {'X-CSRF-Token': rtoken}

        # Repost + Featured tab + Hide post
        rep = reader.post(f'/api/reaction/repost/{pid}', headers=rheaders)
        assert rep.status_code == 200
        assert rep.json['active'] is True
        assert rep.json['count'] == 1
        assert reader.get('/?tab=featured').status_code == 200

        hide = reader.post(f'/api/hide/{pid}', headers=rheaders)
        assert hide.status_code == 200
        assert hide.json['hidden'] is True
        assert b'Medium Story' not in reader.get('/').data

    with app.test_client() as author:
        author.get('/login')
        author.post('/login', data={
            'csrf': csrf_token(author),
            'email': 'medium-author@example.com',
            'password': 'password123'
        })
        notifs = author.get('/api/notifications')
        assert notifs.status_code == 200
        assert notifs.json['unread'] >= 1
        assert author.post('/api/notifications/read', headers={'X-CSRF-Token': csrf_token(author)}).status_code == 200

        # Profile picture (DP) upload + settings pronouns/bio update + removal
        dp_res = author.post(
            '/api/avatar',
            data={'image': (io.BytesIO(b'\x89PNG\r\n\x1a\n'), 'dp.png')},
            headers={'X-CSRF-Token': csrf_token(author)}
        )
        assert dp_res.status_code == 200
        dp_url = dp_res.json['avatar_url']
        assert dp_url.startswith('/static/uploads/dp_')
        assert dp_url.encode() in author.get('/profile').data

        assert author.post('/settings', data={
            'csrf': csrf_token(author),
            'name': 'Author One',
            'pronouns': 'he/him',
            'bio': 'Updated bio',
            'avatar_url': dp_url,
        }).status_code == 302
        prof_html = author.get('/profile').data
        assert b'he/him' in prof_html
        assert dp_url.encode() in prof_html

        clear_res = author.post(
            '/api/avatar',
            json={'avatar_url': ''},
            headers={'X-CSRF-Token': csrf_token(author)}
        )
        assert clear_res.status_code == 200
        assert clear_res.json['avatar_url'] == ''
