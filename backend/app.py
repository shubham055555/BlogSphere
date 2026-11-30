import os
import re
import hmac
import secrets
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, abort, jsonify, flash
)
from markupsafe import Markup, escape
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)
_default_db = 'sqlite:////tmp/blog.db' if os.environ.get('VERCEL') == '1' else 'sqlite:///blog.db'
app.config.update(
    SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
    SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL', _default_db),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=os.environ.get('VERCEL') == '1',
    SESSION_COOKIE_SAMESITE='Lax',
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
)
db = SQLAlchemy(app)
requests_total = Counter('blogsphere_http_requests', 'HTTP requests', ['method', 'status'])

UPLOAD_DIR = Path(__file__).resolve().parent / 'static' / 'uploads'
COVER_PRESETS = [
    ('/static/covers/game-devlog.svg', 'Cave Explorer'),
    ('/static/covers/pushups-timeline.svg', 'Fitness Timeline'),
    ('/static/covers/japanese-gratitude.svg', 'Kyoto Dusk'),
    ('/static/covers/devops-pipeline.svg', 'GitOps Flow'),
    ('/static/covers/ai-agents.svg', 'Neural Constellation'),
    ('/static/covers/minimal-writing.svg', 'Editorial Desk'),
]
TOPICS = ['Technology', 'AI', 'DevOps', 'Science', 'Design', 'Health', 'Culture', 'Writing']


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(200), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    category = db.Column(db.String(60), nullable=False)
    body = db.Column(db.Text, nullable=False)
    cover_image = db.Column(db.String(2048), nullable=True)
    published = db.Column(db.Boolean, default=True, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    author = db.relationship(User)


class Bookmark(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), primary_key=True)


class Like(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), primary_key=True)


class Repost(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), primary_key=True)


class HiddenPost(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), primary_key=True)


class Follow(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    target_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    body = db.Column(db.Text, nullable=False)
    author = db.relationship(User)


class View(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Profile(db.Model):
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    bio = db.Column(db.Text, default='')
    pronouns = db.Column(db.String(40), default='')
    avatar_url = db.Column(db.String(2048), nullable=True)


class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(180), nullable=False, default='Untitled note')
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    actor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    kind = db.Column(db.String(32), nullable=False)
    post_id = db.Column(db.Integer, nullable=True)
    message = db.Column(db.String(280), nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    actor = db.relationship(User, foreign_keys=[actor_id])


def is_safe_cover(image: str) -> bool:
    """Validate cover image URLs: allow HTTPS URLs or local /static/ asset paths."""
    if len(image) > 2048:
        return False
    if image.startswith('/static/') and '..' not in image and not image.startswith('//'):
        return True
    parsed = urlsplit(image)
    return (
        parsed.scheme == 'https'
        and bool(parsed.hostname)
        and not parsed.username
        and not parsed.password
    )


def notify(recipient_id: int, actor_id: int, kind: str, message: str, post_id=None):
    """Create an in-app notification for another user."""
    if recipient_id == actor_id:
        return
    db.session.add(Notification(
        user_id=recipient_id,
        actor_id=actor_id,
        kind=kind,
        post_id=post_id,
        message=message[:280],
    ))


@app.template_filter('excerpt')
def excerpt_filter(text, length=155):
    clean = re.sub(r'!\[[^\]]*\]\([^)]+\)', '', text or '')
    clean = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', clean)
    clean = re.sub(r'[#>*_`~]+', '', clean)
    clean = re.sub(r'\s+', ' ', clean).strip()
    return (clean[:length].rstrip() + '...') if len(clean) > length else clean


@app.template_filter('reading_time')
def reading_time_filter(text):
    words = len((text or '').split())
    return max(1, round(words / 200))


@app.template_filter('mask_email')
def mask_email_filter(email):
    if not email or '@' not in email:
        return email or ''
    local, domain = email.split('@', 1)
    prefix = local[:2] if len(local) > 2 else local[:1]
    return f'{prefix}{"*" * max(4, len(local) - len(prefix))}@{domain}'


def _format_inline(escaped_line: str) -> str:
    """Apply safe inline markdown formatting on an already HTML-escaped string."""
    def _img_repl(m):
        alt, url = m.group(1), m.group(2)
        if is_safe_cover(url):
            return f'<figure class="inline-figure"><img src="{url}" alt="{alt}" loading="lazy" referrerpolicy="no-referrer"></figure>'
        return m.group(0)

    def _link_repl(m):
        label, url = m.group(1), m.group(2)
        parsed = urlsplit(url)
        if parsed.scheme in ('http', 'https') and parsed.hostname:
            return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{label}</a>'
        return label

    escaped_line = re.sub(r'!\[([^\]]*)\]\(([^)\s]+)\)', _img_repl, escaped_line)
    escaped_line = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', _link_repl, escaped_line)
    escaped_line = re.sub(r'`([^`]+)`', r'<code>\1</code>', escaped_line)
    escaped_line = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', escaped_line)
    escaped_line = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', escaped_line)
    return escaped_line


@app.template_filter('render_story')
def render_story_filter(text):
    """Safely render Medium-style article markdown to semantic HTML."""
    lines = (text or '').replace('\r\n', '\n').split('\n')
    out = []
    in_code = False
    code_buf = []
    para_buf = []

    def flush_para():
        if para_buf:
            joined = '<br>'.join(_format_inline(str(escape(l))) for l in para_buf)
            out.append(f'<p>{joined}</p>')
            para_buf.clear()

    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith('```'):
            flush_para()
            if not in_code:
                in_code = True
                code_buf = []
            else:
                out.append(f'<pre><code>{escape(chr(10).join(code_buf))}</code></pre>')
                in_code = False
            continue
        if in_code:
            code_buf.append(raw)
            continue
        if not stripped:
            flush_para()
            continue
        if stripped in ('---', '***'):
            flush_para()
            out.append('<hr class="story-divider">')
        elif stripped.startswith('### '):
            flush_para()
            out.append(f'<h3>{_format_inline(str(escape(stripped[4:])))}</h3>')
        elif stripped.startswith('## '):
            flush_para()
            out.append(f'<h2>{_format_inline(str(escape(stripped[3:])))}</h2>')
        elif stripped.startswith('# '):
            flush_para()
            out.append(f'<h2>{_format_inline(str(escape(stripped[2:])))}</h2>')
        elif stripped.startswith('> '):
            flush_para()
            out.append(f'<blockquote>{_format_inline(str(escape(stripped[2:])))}</blockquote>')
        else:
            para_buf.append(raw)

    flush_para()
    if in_code and code_buf:
        out.append(f'<pre><code>{escape(chr(10).join(code_buf))}</code></pre>')
    return Markup('\n'.join(out))


@app.before_request
def guard():
    if request.endpoint in ('static', 'health', 'metrics', 'deployment_version'):
        return
    if 'csrf' not in session:
        session['csrf'] = secrets.token_hex(32)
    if request.method in ('POST', 'PUT', 'DELETE', 'PATCH'):
        token = request.headers.get('X-CSRF-Token') or request.form.get('csrf', '')
        if not hmac.compare_digest(token, session['csrf']):
            abort(400)
    if request.endpoint not in ('login', 'register', 'landing') and not session.get('uid'):
        return (
            (jsonify(error='Authentication required'), 401)
            if request.path.startswith('/api/')
            else redirect(url_for('login'))
        )


@app.after_request
def count(response):
    requests_total.labels(request.method, str(response.status_code)).inc()
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    return response


def avatar_of(user_or_id):
    uid = user_or_id.id if hasattr(user_or_id, 'id') else user_or_id
    if not uid:
        return None
    prof = db.session.get(Profile, uid)
    return prof.avatar_url if prof and prof.avatar_url else None


@app.context_processor
def context():
    uid = session.get('uid')
    me = db.session.get(User, uid) if uid else None
    unread = Notification.query.filter_by(user_id=uid, is_read=False).count() if uid else 0
    return dict(
        me=me,
        csrf=session.get('csrf', ''),
        unread_notifications=unread,
        topics=TOPICS,
        cover_presets=COVER_PRESETS,
        avatar_of=avatar_of,
    )


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u = User.query.filter_by(email=request.form.get('email', '').strip().lower()).first()
        if u and check_password_hash(u.password, request.form.get('password', '')):
            session.clear()
            session['uid'] = u.id
            return redirect('/')
        flash('Invalid email or password.')
    return render_template('auth.html', register=False)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        pw = request.form.get('password', '')
        if not name or len(name) > 80 or '@' not in email or len(email) > 200 or not 8 <= len(pw) <= 128:
            flash('Enter valid details and a password of 8–128 characters.')
        else:
            u = User(name=name, email=email, password=generate_password_hash(pw))
            db.session.add(u)
            try:
                db.session.commit()
                session.clear()
                session['uid'] = u.id
                return redirect('/')
            except IntegrityError:
                db.session.rollback()
                flash('Email already registered.')
    return render_template('auth.html', register=True)


@app.post('/logout')
def logout():
    session.clear()
    return redirect('/login')


@app.get('/welcome')
def landing():
    preview_posts = Post.query.filter_by(published=True).order_by(Post.id.desc()).limit(3).all()
    return render_template('auth.html', register=False, closed=True, preview_posts=preview_posts)


@app.get('/')
def home():
    uid = session['uid']
    mine = request.args.get('view') == 'mine'
    q = request.args.get('q', '').strip()
    cat = request.args.get('category', '').strip()
    tab = request.args.get('tab', '').strip()

    posts = Post.query.filter_by(author_id=uid) if mine else Post.query.filter_by(published=True)
    if not mine:
        hidden_ids = db.select(HiddenPost.post_id).where(HiddenPost.user_id == uid)
        posts = posts.filter(~Post.id.in_(hidden_ids))
    if q:
        posts = posts.filter(Post.title.ilike('%' + q + '%') | Post.body.ilike('%' + q + '%'))
    if cat:
        posts = posts.filter_by(category=cat)
    if mine and tab in ('draft', 'published'):
        posts = posts.filter_by(published=(tab == 'published'))
    if tab == 'following':
        posts = posts.filter(Post.author_id.in_(db.select(Follow.target_id).where(Follow.user_id == uid)))

    post_list = posts.order_by(Post.id.desc()).all()
    if tab == 'featured' and not mine:
        post_list.sort(
            key=lambda p: (
                Like.query.filter_by(post_id=p.id).count() * 2
                + Comment.query.filter_by(post_id=p.id).count() * 3
                + Repost.query.filter_by(post_id=p.id).count()
            ),
            reverse=True,
        )

    my_notes = Note.query.filter_by(user_id=uid).order_by(Note.id.desc()).all() if (mine and tab == 'notes') else []
    suggested_writers = User.query.filter(User.id != uid).limit(4).all()
    return render_template(
        'home.html',
        posts=post_list,
        my_notes=my_notes,
        suggested_writers=suggested_writers,
        mine=mine,
        q=q,
        cat=cat,
        tab=tab,
        page='Stories' if mine else 'Home',
    )


def accessible(id, owner=False):
    p = db.get_or_404(Post, id)
    if (owner or not p.published) and p.author_id != session['uid']:
        abort(403)
    return p


def fill(p, data):
    title = str(data.get('title', '')).strip()
    body = str(data.get('body', '')).strip()
    category = str(data.get('category', 'General')).strip() or 'General'
    if not title or len(title) > 180 or not body or len(body) > 50000 or not category or len(category) > 60:
        raise ValueError('Invalid title, category or content.')
    if 'cover_image' in data:
        image = str(data.get('cover_image') or '').strip()
        if image and not is_safe_cover(image):
            raise ValueError('Enter a valid HTTPS image URL.')
        p.cover_image = image or None
    p.title = title
    p.body = body
    p.category = category
    p.published = data.get('published') in (True, 'true', 'on', '1')


@app.post('/api/upload-image')
def upload_image():
    if not os.environ.get('CLOUDINARY_URL'):
        return jsonify(error='Image storage is not configured.'), 503

    image = request.files.get('image')
    if not image or not image.filename:
        return jsonify(error='Please select an image.'), 400

    allowed = {'image/jpeg', 'image/png', 'image/webp'}
    if image.mimetype not in allowed:
        return jsonify(error='Only JPG, PNG and WEBP images are allowed.'), 400

    try:
        import cloudinary.uploader
        result = cloudinary.uploader.upload(
            image.stream,
            folder='blogsphere/covers',
            resource_type='image',
            allowed_formats=['jpg', 'jpeg', 'png', 'webp'],
            unique_filename=True,
            overwrite=False,
        )
        return jsonify(url=result['secure_url']), 201
    except Exception as exc:
        app.logger.warning('Cover image upload failed: %s', type(exc).__name__)
        return jsonify(error='Image upload failed. Please try again.'), 502


@app.post('/api/upload-local-image')
def upload_local_image():
    image = request.files.get('image')
    if not image or not image.filename:
        return jsonify(error='Please select an image.'), 400

    ext_map = {
        'image/jpeg': '.jpg',
        'image/png': '.png',
        'image/webp': '.webp',
    }
    ext = ext_map.get(image.mimetype)
    if not ext:
        return jsonify(error='Only JPG, PNG and WEBP images are allowed.'), 400

    try:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        filename = f'{secrets.token_hex(12)}{ext}'
        dest = UPLOAD_DIR / filename
        image.save(dest)
        return jsonify(url=f'/static/uploads/{filename}'), 201
    except OSError:
        return jsonify(error='Local image storage is unavailable; configure CLOUDINARY_URL.'), 503


@app.route('/write', methods=['GET', 'POST'])
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def write(id=None):
    if request.args.get('type') == 'note' and not id and request.method == 'GET':
        return redirect(url_for('notes'))
    p = accessible(id, True) if id else Post(author_id=session['uid'])
    if request.method == 'POST':
        try:
            fill(p, request.form)
            db.session.add(p)
            db.session.commit()
            return redirect(url_for('detail', id=p.id))
        except ValueError as e:
            flash(str(e))
    return render_template('editor.html', p=p, editor_mode=True)


@app.route('/notes', methods=['GET', 'POST'])
def notes():
    uid = session['uid']
    if request.method == 'POST':
        title = request.form.get('title', '').strip() or 'Untitled note'
        body = request.form.get('body', '').strip()
        if body and len(title) <= 180 and len(body) <= 20000:
            db.session.add(Note(user_id=uid, title=title, body=body))
            db.session.commit()
            flash('Private note saved.')
            return redirect(url_for('notes'))
        flash('Please write something in your note.')
    user_notes = Note.query.filter_by(user_id=uid).order_by(Note.id.desc()).all()
    return render_template('notes.html', notes=user_notes)


@app.post('/notes/<int:id>/delete')
def delete_note(id):
    note = db.get_or_404(Note, id)
    if note.user_id != session['uid']:
        abort(403)
    db.session.delete(note)
    db.session.commit()
    return redirect(url_for('notes'))


@app.post('/notes/<int:id>/promote')
def promote_note(id):
    note = db.get_or_404(Note, id)
    if note.user_id != session['uid']:
        abort(403)
    p = Post(
        title=note.title or 'Untitled Story',
        category='General',
        body=note.body,
        published=False,
        author_id=session['uid'],
    )
    db.session.add(p)
    db.session.delete(note)
    db.session.commit()
    return redirect(url_for('write', id=p.id))


@app.get('/post/<int:id>')
def detail(id):
    p = accessible(id)
    if p.published:
        db.session.add(View(post_id=id, user_id=session['uid']))
        db.session.commit()
    more_posts = (
        Post.query.filter(Post.published == True, Post.id != id)
        .order_by(Post.id.desc())
        .limit(3)
        .all()
    )
    return render_template(
        'detail.html',
        p=p,
        comments=Comment.query.filter_by(post_id=id).order_by(Comment.id.desc()).all(),
        more_posts=more_posts,
        author_info=db.session.get(Profile, p.author_id),
    )


@app.post('/delete/<int:id>')
def delete(id):
    p = accessible(id, True)
    clear_post(id)
    db.session.delete(p)
    db.session.commit()
    return redirect('/?view=mine')


def serialize(p):
    return dict(
        id=p.id,
        title=p.title,
        body=p.body,
        category=p.category,
        published=p.published,
        author=p.author.name,
    )


@app.route('/api/posts', methods=['GET', 'POST'])
def api_posts():
    if request.method == 'GET':
        return jsonify([serialize(p) for p in Post.query.filter_by(published=True).all()])
    p = Post(author_id=session['uid'])
    return api_save(p, 201)


def api_save(p, status):
    try:
        fill(p, request.get_json())
        db.session.add(p)
        db.session.commit()
        return jsonify(serialize(p)), status
    except (ValueError, TypeError, AttributeError):
        return jsonify(error='Invalid post data'), 400


@app.route('/api/posts/<int:id>', methods=['GET', 'PUT', 'DELETE'])
def api_post(id):
    p = accessible(id, request.method != 'GET')
    if request.method == 'GET':
        return jsonify(serialize(p))
    if request.method == 'PUT':
        return api_save(p, 200)
    clear_post(id)
    db.session.delete(p)
    db.session.commit()
    return '', 204


@app.context_processor
def release_context():
    return dict(app_version=os.environ.get('APP_VERSION', 'standard'))


@app.get('/version')
def deployment_version():
    return jsonify(
        application='BlogSphere',
        version=os.environ.get('APP_VERSION', 'standard'),
    )


@app.get('/health')
def health():
    db.session.execute(db.text('SELECT 1'))
    return jsonify(status='ok')


@app.get('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}


def error_response(e, code):
    db.session.rollback()
    if request.path.startswith('/api/'):
        return jsonify(error=e.name)
    return render_template('error.html', code=code, message=e.name)


@app.errorhandler(400)
def bad_request(e):
    return error_response(e, 400), 400


@app.errorhandler(403)
def forbidden(e):
    return error_response(e, 403), 403


@app.errorhandler(404)
def not_found(e):
    return error_response(e, 404), 404


@app.errorhandler(500)
def internal_error(e):
    return error_response(e, 500), 500


def clear_post(id):
    for model in (Bookmark, Like, Repost, HiddenPost, Comment, View):
        model.query.filter_by(post_id=id).delete()


@app.context_processor
def extras():
    uid = session.get('uid')
    hidden_ids = db.select(HiddenPost.post_id).where(HiddenPost.user_id == uid) if uid else None
    return dict(
        saved=lambda p: bool(db.session.get(Bookmark, (uid, p.id))),
        liked=lambda p: bool(db.session.get(Like, (uid, p.id))),
        reposted=lambda p: bool(db.session.get(Repost, (uid, p.id))),
        likes=lambda p: Like.query.filter_by(post_id=p.id).count(),
        reposts=lambda p: Repost.query.filter_by(post_id=p.id).count(),
        responses=lambda p: Comment.query.filter_by(post_id=p.id).count(),
        trending=(
            Post.query.filter(Post.published == True, ~Post.id.in_(hidden_ids))
            .order_by(Post.id.desc()).limit(4).all()
            if uid else []
        ),
        following=lambda u: bool(db.session.get(Follow, (uid, u))),
    )


def _toggle_reaction(kind: str, post_id: int):
    p = accessible(post_id)
    if not p.published:
        abort(403)
    model = {'save': Bookmark, 'like': Like, 'repost': Repost}.get(kind)
    if not model:
        abort(404)
    uid = session['uid']
    key = (uid, post_id)
    item = db.session.get(model, key)
    active = False
    if item:
        db.session.delete(item)
    else:
        db.session.add(model(user_id=uid, post_id=post_id))
        active = True
        actor = db.session.get(User, uid)
        if kind == 'like':
            notify(p.author_id, uid, 'like', f'{actor.name} applauded "{p.title}"', post_id)
        elif kind == 'repost':
            notify(p.author_id, uid, 'repost', f'{actor.name} reposted "{p.title}"', post_id)
    db.session.commit()
    count_val = model.query.filter_by(post_id=post_id).count()
    return active, count_val


@app.post('/reaction/<kind>/<int:id>')
def reaction(kind, id):
    _toggle_reaction(kind, id)
    return redirect(url_for('detail', id=id))


@app.post('/api/reaction/<kind>/<int:id>')
def api_reaction(kind, id):
    active, count_val = _toggle_reaction(kind, id)
    return jsonify(active=active, count=count_val)


@app.post('/api/hide/<int:id>')
def api_hide_post(id):
    accessible(id)
    uid = session['uid']
    key = (uid, id)
    item = db.session.get(HiddenPost, key)
    if item:
        db.session.delete(item)
        hidden = False
    else:
        db.session.add(HiddenPost(user_id=uid, post_id=id))
        hidden = True
    db.session.commit()
    return jsonify(hidden=hidden)


@app.post('/comment/<int:id>')
def comment(id):
    p = accessible(id)
    if not p.published:
        abort(403)
    body = request.form.get('body', '').strip()
    if body and len(body) <= 2000:
        uid = session['uid']
        db.session.add(Comment(post_id=id, user_id=uid, body=body))
        actor = db.session.get(User, uid)
        notify(p.author_id, uid, 'comment', f'{actor.name} responded to "{p.title}"', id)
        db.session.commit()
    return redirect(url_for('detail', id=id))


@app.post('/follow/<int:id>')
def follow(id):
    target = db.get_or_404(User, id)
    uid = session['uid']
    if uid != id:
        item = db.session.get(Follow, (uid, id))
        if item:
            db.session.delete(item)
        else:
            db.session.add(Follow(user_id=uid, target_id=id))
            actor = db.session.get(User, uid)
            notify(target.id, uid, 'follow', f'{actor.name} started following you')
        db.session.commit()
    return redirect(request.referrer or url_for('profile', id=id))


@app.post('/api/follow/<int:id>')
def api_follow(id):
    target = db.get_or_404(User, id)
    uid = session['uid']
    if uid == id:
        return jsonify(error='Cannot follow yourself'), 400
    item = db.session.get(Follow, (uid, id))
    if item:
        db.session.delete(item)
        is_following = False
    else:
        db.session.add(Follow(user_id=uid, target_id=id))
        is_following = True
        actor = db.session.get(User, uid)
        notify(target.id, uid, 'follow', f'{actor.name} started following you')
    db.session.commit()
    return jsonify(following=is_following)


@app.get('/api/notifications')
def api_notifications():
    uid = session['uid']
    items = (
        Notification.query.filter_by(user_id=uid)
        .order_by(Notification.id.desc())
        .limit(20)
        .all()
    )
    return jsonify(
        unread=sum(1 for n in items if not n.is_read),
        items=[
            dict(
                id=n.id,
                kind=n.kind,
                message=n.message,
                post_id=n.post_id,
                is_read=n.is_read,
                actor=n.actor.name,
                created_at=n.created_at.strftime('%b %d'),
            )
            for n in items
        ],
    )


@app.post('/api/notifications/read')
def api_notifications_read():
    Notification.query.filter_by(user_id=session['uid'], is_read=False).update({'is_read': True})
    db.session.commit()
    return jsonify(ok=True)


@app.get('/library')
def library():
    uid = session['uid']
    history = request.args.get('tab') == 'history'
    ids = (
        db.select(View.post_id).where(View.user_id == uid)
        if history
        else db.select(Bookmark.post_id).where(Bookmark.user_id == uid)
    )
    return render_template(
        'home.html',
        page='Library',
        tab='history' if history else 'saved',
        posts=Post.query.filter(Post.id.in_(ids), Post.published == True).order_by(Post.id.desc()).all(),
    )


@app.get('/profile')
@app.get('/profile/<int:id>')
def profile(id=None):
    u = db.get_or_404(User, id or session['uid'])
    info = db.session.get(Profile, u.id)
    followers_count = Follow.query.filter_by(target_id=u.id).count()
    following_count = Follow.query.filter_by(user_id=u.id).count()
    return render_template(
        'profile.html',
        u=u,
        info=info,
        followers_count=followers_count,
        following_count=following_count,
        posts=Post.query.filter_by(author_id=u.id, published=True).order_by(Post.id.desc()).all(),
    )


@app.route('/settings', methods=['GET', 'POST'])
def settings():
    u = db.session.get(User, session['uid'])
    info = db.session.get(Profile, u.id)
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        bio = request.form.get('bio', '').strip()
        pronouns = request.form.get('pronouns', '').strip() if 'pronouns' in request.form else None
        has_avatar_field = 'avatar_url' in request.form
        avatar_val = request.form.get('avatar_url', '').strip() if has_avatar_field else None
        if avatar_val and not is_safe_cover(avatar_val):
            flash('Enter a valid HTTPS image URL or upload a photo.')
            return render_template('settings.html', u=u, info=info)
        if name and len(name) <= 80 and len(bio) <= 2000 and (pronouns is None or len(pronouns) <= 40):
            u.name = name
            if not info:
                info = Profile(user_id=u.id)
                db.session.add(info)
            info.bio = bio
            if pronouns is not None:
                info.pronouns = pronouns
            if has_avatar_field:
                info.avatar_url = avatar_val or None
            db.session.commit()
            flash('Profile updated.')
            return redirect('/profile')
        flash('Invalid profile details.')
    return render_template('settings.html', u=u, info=info)


@app.post('/api/avatar')
def api_avatar():
    uid = session['uid']
    info = db.session.get(Profile, uid)
    if not info:
        info = Profile(user_id=uid, bio='')
        db.session.add(info)

    image = request.files.get('image')
    if image and image.filename:
        ext_map = {
            'image/jpeg': '.jpg',
            'image/png': '.png',
            'image/webp': '.webp',
            'image/gif': '.gif',
        }
        ext = ext_map.get(image.mimetype)
        if not ext:
            return jsonify(error='Only JPG, PNG, GIF and WEBP images are allowed.'), 400

        if os.environ.get('CLOUDINARY_URL'):
            try:
                import cloudinary.uploader
                result = cloudinary.uploader.upload(
                    image.stream,
                    folder='blogsphere/avatars',
                    resource_type='image',
                    allowed_formats=['jpg', 'jpeg', 'png', 'webp', 'gif'],
                    unique_filename=True,
                    overwrite=False,
                )
                info.avatar_url = result['secure_url']
                db.session.commit()
                return jsonify(avatar_url=info.avatar_url), 200
            except Exception as exc:
                app.logger.warning('Avatar upload failed: %s', type(exc).__name__)
                return jsonify(error='Avatar upload failed. Please try again.'), 502

        try:
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            filename = f'dp_{secrets.token_hex(12)}{ext}'
            image.save(UPLOAD_DIR / filename)
            info.avatar_url = f'/static/uploads/{filename}'
            db.session.commit()
            return jsonify(avatar_url=info.avatar_url), 200
        except OSError:
            return jsonify(error='Local avatar storage is unavailable; configure CLOUDINARY_URL.'), 503

    data = request.get_json(silent=True) or request.form
    avatar_val = str(data.get('avatar_url', '') or '').strip()
    if avatar_val and not is_safe_cover(avatar_val):
        return jsonify(error='Invalid avatar image URL.'), 400
    info.avatar_url = avatar_val or None
    db.session.commit()
    return jsonify(avatar_url=info.avatar_url or ''), 200


@app.get('/stats')
def stats():
    uid = session['uid']
    posts = Post.query.filter_by(author_id=uid).all()
    ids = [p.id for p in posts]
    return render_template(
        'stats.html',
        posts=posts,
        views=View.query.filter(View.post_id.in_(ids)).count() if ids else 0,
        fans=Follow.query.filter_by(target_id=uid).count(),
        total_likes=Like.query.filter(Like.post_id.in_(ids)).count() if ids else 0,
        view_count=lambda p: View.query.filter_by(post_id=p.id).count(),
    )


@app.get('/following')
def writers():
    uid = session['uid']
    users = User.query.filter(User.id != uid).all()
    profiles = {p.user_id: p.bio for p in Profile.query.all()}
    return render_template('writers.html', users=users, profiles=profiles)


def _seed_demo_if_empty():
    """Populate initial editorial stories and writers for non-test databases."""
    if app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:':
        return
    if User.query.count() > 0:
        return

    demo_pw = generate_password_hash(secrets.token_hex(16))
    authors = [
        User(name='Cole Frederick', email='cole@blogsphere.demo', password=demo_pw),
        User(name='Quietly Human', email='quietly@blogsphere.demo', password=demo_pw),
        User(name='Eric Weiner', email='eric@blogsphere.demo', password=demo_pw),
        User(name='Elena Vance', email='elena@blogsphere.demo', password=demo_pw),
    ]
    db.session.add_all(authors)
    db.session.flush()

    db.session.add_all([
        Profile(user_id=authors[0].id, bio='Indie game developer sharing devlogs, rendering notes, and level design lessons.'),
        Profile(user_id=authors[1].id, bio='Writing honest, evidence-backed essays on habits, focus, and daily health.'),
        Profile(user_id=authors[2].id, bio='Author and essayist exploring philosophy, travel, and forgotten wisdom.'),
        Profile(user_id=authors[3].id, bio='Staff platform engineer writing about GitOps, Kubernetes, and resilient systems.'),
    ])

    stories = [
        Post(
            title='Designing a Game: A Devlog for Cave Explorer',
            category='Science',
            cover_image='/static/covers/game-devlog.svg',
            published=True,
            author_id=authors[0].id,
            body=(
                'A Devlog for Cave Explorer\n\n'
                'Building an atmospheric underground world starts with **lighting before geometry**. '
                'When players hold a single lantern in a cavernous room, every shadow becomes a landmark.\n\n'
                '## Why Darkness Guides Better Than Arrows\n\n'
                'Instead of plastering minimaps across the HUD, we placed subtle bioluminescent moss along paths that lead toward exits.\n\n'
                '> Good level design whispers where to go; great level design lets you feel clever for noticing.\n\n'
                'Over the past six weeks we rebuilt our tile collision pass and cut frame spikes from 28ms down to 4ms.'
            ),
        ),
        Post(
            title='I Researched What 20 Push-Ups a Day Does to Your Body. Here’s the Honest Timeline',
            category='Health',
            cover_image='/static/covers/pushups-timeline.svg',
            published=True,
            author_id=authors[1].id,
            body=(
                'No one has ever tested 100 push-ups a day in a proper trial. Here is what research does show about a much smaller habit.\n\n'
                '## Week 1 to Week 3: Neural Adaptation\n\n'
                'The earliest strength gains have almost nothing to do with muscle size. Your nervous system simply learns to recruit motor units together.\n\n'
                '## Week 4 to Week 12: Consistency Compounds\n\n'
                'Twenty clean repetitions take under ninety seconds. That tiny frictionless threshold is the entire secret behind lasting upper-body endurance.'
            ),
        ),
        Post(
            title='What a 1,000-Year-Old Japanese Writer Taught Me About Gratitude',
            category='Culture',
            cover_image='/static/covers/japanese-gratitude.svg',
            published=True,
            author_id=authors[2].id,
            body=(
                'In the tenth century, Sei Shōnagon kept a notebook of small, fleeting things that sparked quiet delight.\n\n'
                '## Noticing the Ordinary\n\n'
                'Gratitude rarely arrives during grand milestones. It lives in **rain on cedar leaves**, warm tea on a cold morning, and unhurried conversation.\n\n'
                '> Things that quicken the heart: sparrows feeding their young, passing a place where babies are playing.'
            ),
        ),
        Post(
            title='Blue-Green Deployments and GitOps Without Downtime',
            category='DevOps',
            cover_image='/static/covers/devops-pipeline.svg',
            published=True,
            author_id=authors[3].id,
            body=(
                'Shipping production changes on a Friday should feel boring. Here is how separating Blue and Green releases eliminates deployment anxiety.\n\n'
                '## Immutable Previews\n\n'
                'Every merge builds a verified container image, runs automated tests, and promotes the Green manifest only after health checks pass.\n\n'
                '```bash\nkubectl rollout status deployment/blogsphere-green\n```'
            ),
        ),
        Post(
            title='Designing Calm AI Interfaces That Respect Human Attention',
            category='AI',
            cover_image='/static/covers/ai-agents.svg',
            published=True,
            author_id=authors[0].id,
            body=(
                'The best AI workflows do not interrupt your thinking with endless chat bubbles. They sit quietly beside your work until asked.\n\n'
                '## Principles for Editorial Software\n\n'
                '1. Keep the canvas uncluttered.\n'
                '2. Surface context without stealing focus.\n'
                '3. Always leave final judgment with the author.'
            ),
        ),
        Post(
            title='The Craft of Writing in a Distraction-Free Space',
            category='Writing',
            cover_image='/static/covers/minimal-writing.svg',
            published=True,
            author_id=authors[2].id,
            body=(
                'When a writing tool removes sidebars, popups, and formatting clutter, your first draft flows twice as fast.\n\n'
                'Start with a clear title, trust a clean blank page, and edit only after the whole idea is on paper.'
            ),
        ),
    ]
    db.session.add_all(stories)
    db.session.flush()

    # Seed realistic engagement counts for Featured & Staff Picks
    for idx, story in enumerate(stories):
        for actor in authors:
            if actor.id != story.author_id and (idx + actor.id) % 2 == 0:
                db.session.add(Like(user_id=actor.id, post_id=story.id))
        if idx < 3:
            db.session.add(Repost(user_id=authors[(idx + 1) % 4].id, post_id=story.id))
            db.session.add(Comment(
                post_id=story.id,
                user_id=authors[(idx + 2) % 4].id,
                body='Thoughtful read — loved the practical framing here.',
            ))
    db.session.commit()


def _ensure_schema():
    """Safely add new columns to existing SQLite/PostgreSQL tables without losing user data."""
    if db.engine.dialect.name == 'sqlite':
        cols = [row[1] for row in db.session.execute(db.text('PRAGMA table_info(profile)')).fetchall()]
        if 'avatar_url' not in cols:
            db.session.execute(db.text('ALTER TABLE profile ADD COLUMN avatar_url VARCHAR(2048)'))
        if 'pronouns' not in cols:
            db.session.execute(db.text("ALTER TABLE profile ADD COLUMN pronouns VARCHAR(40) DEFAULT ''"))
        db.session.commit()
    elif db.engine.dialect.name == 'postgresql':
        db.session.execute(db.text('ALTER TABLE profile ADD COLUMN IF NOT EXISTS avatar_url VARCHAR(2048)'))
        db.session.execute(db.text("ALTER TABLE profile ADD COLUMN IF NOT EXISTS pronouns VARCHAR(40) DEFAULT ''"))
        db.session.commit()


with app.app_context():
    db.create_all()
    _ensure_schema()
    _seed_demo_if_empty()
