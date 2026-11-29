import os, secrets, hmac
from datetime import datetime, timezone
from urllib.parse import urlsplit
from flask import Flask, render_template, request, redirect, url_for, session, abort, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
app=Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32), SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL','sqlite:///blog.db'), SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SECURE=os.environ.get('VERCEL') == '1', SESSION_COOKIE_SAMESITE='Lax', MAX_CONTENT_LENGTH=1024*1024)
db=SQLAlchemy(app)
requests_total=Counter('blogsphere_http_requests','HTTP requests',['method','status'])
class User(db.Model):
 id=db.Column(db.Integer,primary_key=True)
 name=db.Column(db.String(80),nullable=False)
 email=db.Column(db.String(200),unique=True,nullable=False)
 password=db.Column(db.String(256),nullable=False)
class Post(db.Model):
 id=db.Column(db.Integer,primary_key=True)
 title=db.Column(db.String(180),nullable=False)
 category=db.Column(db.String(60),nullable=False)
 body=db.Column(db.Text,nullable=False)
 cover_image=db.Column(db.String(2048),nullable=True)
 published=db.Column(db.Boolean,default=True,nullable=False)
 author_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False)
 author=db.relationship(User)
@app.before_request
def guard():
 if request.endpoint in ('static','health','metrics','deployment_version'): return
 if 'csrf' not in session: session['csrf']=secrets.token_hex(32)
 if request.method in ('POST','PUT','DELETE','PATCH'):
  token=request.headers.get('X-CSRF-Token') or request.form.get('csrf','')
  if not hmac.compare_digest(token,session['csrf']): abort(400)
 if request.endpoint not in ('login','register','landing') and not session.get('uid'):
  return (jsonify(error='Authentication required'),401) if request.path.startswith('/api/') else redirect(url_for('login'))
@app.after_request
def count(response):
 requests_total.labels(request.method,str(response.status_code)).inc()
 response.headers['X-Content-Type-Options']='nosniff'
 response.headers['X-Frame-Options']='DENY'
 return response
@app.context_processor
def context(): return dict(me=db.session.get(User,session['uid']) if session.get('uid') else None,csrf=session.get('csrf',''))
@app.route('/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  u=User.query.filter_by(email=request.form.get('email','').strip().lower()).first()
  if u and check_password_hash(u.password,request.form.get('password','')):
   session.clear(); session['uid']=u.id; return redirect('/')
  flash('Invalid email or password.')
 return render_template('auth.html',register=False)
@app.route('/register',methods=['GET','POST'])
def register():
 if request.method=='POST':
  name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); pw=request.form.get('password','')
  if not name or len(name)>80 or '@' not in email or len(email)>200 or not 8<=len(pw)<=128: flash('Enter valid details and a password of 8–128 characters.')
  else:
   u=User(name=name,email=email,password=generate_password_hash(pw)); db.session.add(u)
   try: db.session.commit(); session.clear(); session['uid']=u.id; return redirect('/')
   except IntegrityError: db.session.rollback(); flash('Email already registered.')
 return render_template('auth.html',register=True)
@app.post('/logout')
def logout(): session.clear(); return redirect('/login')
@app.get('/welcome')
def landing(): return render_template('auth.html',register=False,closed=True)
@app.get('/')
def home():
 mine=request.args.get('view')=='mine'; q=request.args.get('q','').strip(); cat=request.args.get('category','')
 posts=Post.query.filter_by(author_id=session['uid']) if mine else Post.query.filter_by(published=True)
 if q: posts=posts.filter(Post.title.ilike('%'+q+'%'))
 if cat: posts=posts.filter_by(category=cat)
 if mine and request.args.get('tab') in ('draft','published'): posts=posts.filter_by(published=request.args['tab']=='published')
 if request.args.get('tab')=='following': posts=posts.filter(Post.author_id.in_(db.select(Follow.target_id).where(Follow.user_id==session['uid'])))
 return render_template('home.html',posts=posts.order_by(Post.id.desc()).all(),mine=mine,q=q,cat=cat, page='Stories' if mine else 'Home')
def accessible(id,owner=False):
 p=db.get_or_404(Post,id)
 if (owner or not p.published) and p.author_id!=session['uid']: abort(403)
 return p
def fill(p,data):
 title=str(data.get('title','')).strip(); body=str(data.get('body','')).strip(); category=str(data.get('category','General')).strip()
 if not title or len(title)>180 or not body or len(body)>50000 or not category or len(category)>60: raise ValueError('Invalid title, category or content.')
 if 'cover_image' in data:
  image=str(data.get('cover_image') or '').strip()
  if image:
   parsed=urlsplit(image)
   if len(image)>2048 or parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password:
    raise ValueError('Enter a valid HTTPS image URL.')
  p.cover_image=image or None
 p.title=title; p.body=body; p.category=category; p.published=data.get('published') in (True,'true','on','1')

@app.post('/api/upload-image')
def upload_image():
 if not os.environ.get('CLOUDINARY_URL'):
  return jsonify(error='Image storage is not configured.'),503

 image=request.files.get('image')

 if not image or not image.filename:
  return jsonify(error='Please select an image.'),400

 allowed={'image/jpeg','image/png','image/webp'}

 if image.mimetype not in allowed:
  return jsonify(error='Only JPG, PNG and WEBP images are allowed.'),400

 try:
  import cloudinary.uploader

  result=cloudinary.uploader.upload(
   image.stream,
   folder='blogsphere/covers',
   resource_type='image',
   allowed_formats=['jpg','jpeg','png','webp'],
   unique_filename=True,
   overwrite=False
  )

  return jsonify(url=result['secure_url']),201

 except Exception as exc:
  app.logger.warning(
   'Cover image upload failed: %s',
   type(exc).__name__
  )
  return jsonify(error='Image upload failed. Please try again.'),502

@app.route('/write',methods=['GET','POST'])
@app.route('/edit/<int:id>',methods=['GET','POST'])
def write(id=None):
 p=accessible(id,True) if id else Post(author_id=session['uid'])
 if request.method=='POST':
  try: fill(p,request.form); db.session.add(p); db.session.commit(); return redirect(url_for('detail',id=p.id))
  except ValueError as e: flash(str(e))
 return render_template('editor.html',p=p)
@app.get('/post/<int:id>')
def detail(id):
 p=accessible(id)
 if p.published: db.session.add(View(post_id=id,user_id=session['uid'])); db.session.commit()
 return render_template('detail.html',p=p,comments=Comment.query.filter_by(post_id=id).order_by(Comment.id.desc()).all())
@app.post('/delete/<int:id>')
def delete(id):
 p=accessible(id,True); clear_post(id); db.session.delete(p); db.session.commit(); return redirect('/?view=mine')
def serialize(p): return dict(id=p.id,title=p.title,body=p.body,category=p.category,published=p.published,author=p.author.name)
@app.route('/api/posts',methods=['GET','POST'])
def api_posts():
 if request.method=='GET': return jsonify([serialize(p) for p in Post.query.filter_by(published=True).all()])
 p=Post(author_id=session['uid']); return api_save(p,201)
def api_save(p,status):
 try: fill(p,request.get_json()); db.session.add(p); db.session.commit(); return jsonify(serialize(p)),status
 except (ValueError,TypeError,AttributeError): return jsonify(error='Invalid post data'),400
@app.route('/api/posts/<int:id>',methods=['GET','PUT','DELETE'])
def api_post(id):
 p=accessible(id,request.method!='GET')
 if request.method=='GET': return jsonify(serialize(p))
 if request.method=='PUT': return api_save(p,200)
 clear_post(id); db.session.delete(p); db.session.commit(); return '',204
@app.context_processor
def release_context():
    return dict(app_version=os.environ.get('APP_VERSION', 'standard'))

@app.get('/version')
def deployment_version():
    return jsonify(
        application='BlogSphere',
        version=os.environ.get('APP_VERSION', 'standard')
    )

@app.get('/health')
def health(): db.session.execute(db.text('SELECT 1')); return jsonify(status='ok')
@app.get('/metrics')
def metrics(): return generate_latest(),200,{'Content-Type':CONTENT_TYPE_LATEST}
def error_response(e, code):
    db.session.rollback()
    if request.path.startswith('/api/'):
        return jsonify(error=e.name)
    return render_template(
        'error.html', code=code, message=e.name
    )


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


class Bookmark(db.Model):
 user_id=db.Column(db.Integer,db.ForeignKey('user.id'),primary_key=True)
 post_id=db.Column(db.Integer,db.ForeignKey('post.id'),primary_key=True)
class Like(db.Model):
 user_id=db.Column(db.Integer,db.ForeignKey('user.id'),primary_key=True)
 post_id=db.Column(db.Integer,db.ForeignKey('post.id'),primary_key=True)
class Follow(db.Model):
 user_id=db.Column(db.Integer,db.ForeignKey('user.id'),primary_key=True)
 target_id=db.Column(db.Integer,db.ForeignKey('user.id'),primary_key=True)
class Comment(db.Model):
 id=db.Column(db.Integer,primary_key=True)
 post_id=db.Column(db.Integer,db.ForeignKey('post.id'),nullable=False)
 user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False)
 body=db.Column(db.Text,nullable=False)
 author=db.relationship(User)
class View(db.Model):
 id=db.Column(db.Integer,primary_key=True)
 post_id=db.Column(db.Integer,db.ForeignKey('post.id'),nullable=False)
 user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False)
 created=db.Column(db.DateTime,default=lambda:datetime.now(timezone.utc))
class Profile(db.Model):
 user_id=db.Column(db.Integer,db.ForeignKey('user.id'),primary_key=True)
 bio=db.Column(db.Text,default='')
def clear_post(id):
 for model in (Bookmark,Like,Comment,View): model.query.filter_by(post_id=id).delete()
@app.context_processor
def extras():
 uid=session.get('uid')
 return dict(saved=lambda p: bool(db.session.get(Bookmark,(uid,p.id))),liked=lambda p:bool(db.session.get(Like,(uid,p.id))),likes=lambda p:Like.query.filter_by(post_id=p.id).count(),responses=lambda p:Comment.query.filter_by(post_id=p.id).count(), trending=Post.query.filter_by(published=True).order_by(Post.id.desc()).limit(4).all() if uid else [],following=lambda u:bool(db.session.get(Follow,(uid,u))))
@app.post('/reaction/<kind>/<int:id>')
def reaction(kind,id):
 p=accessible(id)
 if not p.published: abort(403)
 model={'save':Bookmark,'like':Like}.get(kind)
 if not model: abort(404)
 key=(session['uid'],id); item=db.session.get(model,key)
 if item: db.session.delete(item)
 else: db.session.add(model(user_id=key[0],post_id=id))
 db.session.commit(); return redirect(url_for('detail',id=id))
@app.post('/comment/<int:id>')
def comment(id):
 if not accessible(id).published: abort(403)
 body=request.form.get('body','').strip()
 if body and len(body)<=2000: db.session.add(Comment(post_id=id,user_id=session['uid'],body=body)); db.session.commit()
 return redirect(url_for('detail',id=id))
@app.post('/follow/<int:id>')
def follow(id):
 db.get_or_404(User,id); uid=session['uid']
 if uid!=id:
  item=db.session.get(Follow,(uid,id))
  if item: db.session.delete(item)
  else: db.session.add(Follow(user_id=uid,target_id=id))
  db.session.commit()
 return redirect(url_for('profile',id=id))
@app.get('/library')
def library():
 uid=session['uid']; history=request.args.get('tab')=='history'
 ids=db.select(View.post_id).where(View.user_id==uid) if history else db.select(Bookmark.post_id).where(Bookmark.user_id==uid)
 return render_template('home.html',page='Library',posts=Post.query.filter(Post.id.in_(ids),Post.published==True).order_by(Post.id.desc()).all())
@app.get('/profile')
@app.get('/profile/<int:id>')
def profile(id=None):
 u=db.get_or_404(User,id or session['uid']); info=db.session.get(Profile,u.id)
 return render_template('profile.html',u=u,info=info,posts=Post.query.filter_by(author_id=u.id,published=True).all())
@app.route('/settings',methods=['GET','POST'])
def settings():
 u=db.session.get(User,session['uid']); info=db.session.get(Profile,u.id)
 if request.method=='POST':
  name=request.form.get('name','').strip(); bio=request.form.get('bio','').strip()
  if name and len(name)<=80 and len(bio)<=2000:
   u.name=name
   if not info: info=Profile(user_id=u.id); db.session.add(info)
   info.bio=bio; db.session.commit(); return redirect('/profile')
  flash('Invalid profile details.')
 return render_template('settings.html',u=u,info=info)
@app.get('/stats')
def stats():
 uid=session['uid']; posts=Post.query.filter_by(author_id=uid).all(); ids=[p.id for p in posts]
 return render_template('stats.html',posts=posts,views=View.query.filter(View.post_id.in_(ids)).count(),fans=Follow.query.filter_by(target_id=uid).count(),total_likes=Like.query.filter(Like.post_id.in_(ids)).count(),view_count=lambda p:View.query.filter_by(post_id=p.id).count())
@app.get('/following')
def writers(): return render_template('writers.html',users=User.query.filter(User.id!=session['uid']).all())
with app.app_context(): db.create_all()
