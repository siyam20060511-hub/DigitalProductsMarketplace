from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from http.cookies import SimpleCookie
from http import cookies
import sqlite3, hashlib, hmac, os, secrets, json, html, re
from datetime import datetime
from pathlib import Path

BASE=Path(__file__).parent
DB=BASE/'marketplace.db'
SECRET=os.environ.get('APP_SECRET','change-this-secret-before-deployment').encode()

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c

def pw_hash(p,s=None):
    s=s or secrets.token_hex(16); return s+'$'+hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),180000).hex()
def pw_ok(p,v):
    try:
        s,x=v.split('$'); return hmac.compare_digest(hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),180000).hex(),x)
    except: return False

def init_db():
    c=db(); c.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'customer', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
    CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL, price REAL NOT NULL CHECK(price>=0), category_id INTEGER REFERENCES categories(id), file_name TEXT NOT NULL DEFAULT 'Digital download', cover TEXT NOT NULL DEFAULT '✦', featured INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), total REAL NOT NULL, status TEXT NOT NULL DEFAULT 'PAID_TEST', payment_ref TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS order_items(id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE, product_id INTEGER NOT NULL REFERENCES products(id), price REAL NOT NULL, quantity INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS reviews(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), product_id INTEGER REFERENCES products(id), rating INTEGER CHECK(rating BETWEEN 1 AND 5), comment TEXT, UNIQUE(user_id,product_id));
    ''')
    if not c.execute('select count(*) n from categories').fetchone()['n']:
        c.executemany('insert into categories(name) values(?)',[('Templates',),('Design Assets',),('E-books',),('Development',)])
    if not c.execute('select count(*) n from products').fetchone()['n']:
        items=[('Minimal Brand Kit','A clean identity starter pack with logo layouts, colour palette and brand guidelines.',18,'Design Assets','✳',1),('Notion Productivity OS','A practical workspace for goals, projects, habits and weekly planning.',12,'Templates','▦',1),('The Freelance Playbook','A concise guide to proposals, pricing, client onboarding and delivery.',9,'E-books','▤',0),('Portfolio Website UI Kit','Responsive portfolio components and polished page layouts.',24,'Templates','◈',1),('Python Starter Bundle','Beginner-friendly exercises, examples and project worksheets.',15,'Development','⌘',0),('Social Media Pack','Editable post and story templates for consistent campaigns.',14,'Design Assets','✺',0)]
        for t,d,p,cat,cover,f in items:
            cid=c.execute('select id from categories where name=?',(cat,)).fetchone()['id']; c.execute('insert into products(title,description,price,category_id,cover,featured) values(?,?,?,?,?,?)',(t,d,p,cid,cover,f))
    if not c.execute("select id from users where email='siyam@marketplace.test'").fetchone(): c.execute('insert into users(name,email,password_hash,role) values(?,?,?,?)',('Marketplace Admin','admin@marketplace.test',pw_hash('siyam123!'),'admin'))
    c.commit(); c.close()

def esc(x): return html.escape(str(x if x is not None else ''))
def money(x): return '$'+format(float(x),'.2f')
def signed(v): return v+'.'+hmac.new(SECRET,v.encode(),hashlib.sha256).hexdigest()
def unsign(v):
    try:
        x,s=v.rsplit('.',1); return x if hmac.compare_digest(s,hmac.new(SECRET,x.encode(),hashlib.sha256).hexdigest()) else None
    except: return None

CSS='''*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,Arial;color:#172033;background:#f7f8fc}a{text-decoration:none;color:inherit}.nav{height:76px;background:#fff;border-bottom:1px solid #e8eaf1;display:flex;align-items:center;justify-content:space-between;padding:0 max(calc((100vw - 1160px)/2),24px);position:sticky;top:0;z-index:3}.brand{font-size:20px;font-weight:850;letter-spacing:-.8px}.brand b{color:#6558e8}.links{display:flex;gap:24px;align-items:center;font-size:14px;color:#566078}.btn{display:inline-block;background:#6658e8;color:#fff;border:0;border-radius:11px;padding:12px 18px;font-weight:700;cursor:pointer}.btn.light{background:#f0efff;color:#5b50d6}.btn.dark{background:#172033}.wrap{max-width:1160px;margin:auto;padding:38px 24px}.hero{background:linear-gradient(120deg,#191d39,#403b83 65%,#786be9);color:white;border-radius:26px;padding:54px;display:grid;grid-template-columns:1.35fr .65fr;gap:25px;overflow:hidden}.hero h1{font-size:48px;line-height:1.08;letter-spacing:-2px;margin:12px 0}.hero p{color:#d7d7f5;line-height:1.7;max-width:570px}.orb{width:210px;height:210px;border-radius:50%;background:radial-gradient(circle at 30% 30%,#fff,#b8b0ff 28%,#7669e9 70%);margin:auto;box-shadow:0 0 80px #9b8cff88}.eyebrow{font-size:12px;text-transform:uppercase;letter-spacing:2px;color:#a8a2ff;font-weight:800}.sectionhead{display:flex;justify-content:space-between;align-items:end;margin:42px 0 20px}.sectionhead h2{margin:0;font-size:28px;letter-spacing:-1px}.muted{color:#778097}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}.product{background:#fff;border:1px solid #e9ebf2;border-radius:18px;padding:18px;box-shadow:0 5px 18px #20294b08}.cover{height:155px;border-radius:13px;background:linear-gradient(135deg,#efedff,#d9d5ff);display:grid;place-items:center;font-size:55px;color:#6459d9;margin-bottom:16px}.product h3{margin:7px 0;font-size:18px}.tag{font-size:11px;color:#6459d9;background:#f0efff;border-radius:30px;padding:6px 10px;font-weight:750}.price{font-size:20px;font-weight:850}.row{display:flex;align-items:center;justify-content:space-between;gap:12px}.product p{color:#778097;font-size:13px;line-height:1.55;min-height:40px}.footer{padding:35px 24px;text-align:center;color:#8991a5;font-size:13px}.panel{background:white;border:1px solid #e8eaf1;border-radius:18px;padding:26px;max-width:650px;margin:20px auto}.field{margin:15px 0}.field label{display:block;font-size:13px;font-weight:700;margin-bottom:7px}.field input,.field textarea,.field select{width:100%;border:1px solid #dfe2ec;border-radius:10px;padding:12px;font:inherit}.field textarea{min-height:100px}.notice{padding:13px 16px;border-radius:10px;background:#edfff5;color:#17663c;margin:12px 0}.error{background:#fff0f0;color:#a33232}.table{width:100%;border-collapse:collapse;background:#fff}.table td,.table th{padding:14px;border-bottom:1px solid #eceef4;text-align:left;font-size:14px}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.stat{padding:20px;border:1px solid #e8eaf1;background:#fff;border-radius:16px}.stat strong{display:block;font-size:27px;margin-top:8px}@media(max-width:760px){.hero{grid-template-columns:1fr;padding:32px}.hero h1{font-size:36px}.orb{display:none}.grid{grid-template-columns:1fr}.links{gap:10px}.nav{padding:0 16px}.wrap{padding:24px 16px}.stats{grid-template-columns:1fr}}'''

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a): pass
 def user(self):
    ck=SimpleCookie(self.headers.get('Cookie','')); tok=ck['session'].value if 'session' in ck else ''; uid=unsign(tok) if tok else None
    if not uid:return None
    c=db(); u=c.execute('select id,name,email,role from users where id=?',(uid,)).fetchone(); c.close(); return u
 def send(self,body,status=200,ctype='text/html; charset=utf-8',headers=None):
    b=body.encode() if isinstance(body,str) else body; self.send_response(status); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(b))); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'self' 'unsafe-inline'; img-src 'self' data:");
    for k,v in (headers or {}).items():self.send_header(k,v)
    self.end_headers(); self.wfile.write(b)
 def redirect(self,url,extra=None): self.send('',303,headers={'Location':url,**(extra or {})})
 def form(self):
    n=int(self.headers.get('Content-Length','0')); return {k:v[0] for k,v in parse_qs(self.rfile.read(n).decode(),keep_blank_values=True).items()}
 def page(self,title,content):
    u=self.user(); nav='<a href="/">Home</a><a href="/catalog">Marketplace</a>'
    if u: nav+=f'<a href="/orders">My orders</a>'+('<a href="/admin">Admin</a>' if u['role']=='admin' else '')+f'<span>Hi, {esc(u["name"])}</span><a href="/logout">Logout</a>'
    else: nav+='<a href="/login">Login</a><a class="btn" href="/register">Get started</a>'
    self.send(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | PixelMarket</title><style>{CSS}</style></head><body><header class="nav"><a class="brand" href="/">pixel<b>market.</b></a><nav class="links">{nav}</nav></header>{content}<footer class="footer">© 2026 PixelMarket · Digital goods, instantly delivered · Demo checkout only</footer></body></html>')
 def do_GET(self):
    p=urlparse(self.path); path=p.path; q=parse_qs(p.query); u=self.user(); c=db()
    if path=='/static/style.css': self.send(CSS,ctype='text/css'); return
    if path=='/logout': self.redirect('/',{'Set-Cookie':'session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax'}); return
    if path=='/':
      products=c.execute('select p.*,cat.name category from products p left join categories cat on cat.id=p.category_id order by p.featured desc,p.id desc limit 3').fetchall()
      cards=''.join(self.card(x) for x in products)
      self.page('Digital Products Marketplace',f'''<main class="wrap"><section class="hero"><div><div class="eyebrow">THE CREATOR ECONOMY, SIMPLIFIED</div><h1>Ideas worth<br>downloading.</h1><p>Discover practical digital products made to help you create, learn and work smarter. One marketplace. Instant access.</p><a class="btn" href="/catalog">Explore marketplace →</a></div><div class="orb"></div></section><div class="sectionhead"><div><div class="eyebrow" style="color:#6658e8">CURATED FOR YOU</div><h2>Featured products</h2></div><a class="muted" href="/catalog">View all →</a></div><section class="grid">{cards}</section><section class="sectionhead"><div><h2>Simple, secure, instant.</h2><p class="muted">Browse · Checkout · Access your digital purchases</p></div></section></main>''')
    elif path=='/catalog':
      term=q.get('q',[''])[0]; cat=q.get('category',[''])[0]; sql='select p.*,cat.name category from products p left join categories cat on cat.id=p.category_id where 1=1'; args=[]
      if term:sql+=' and (p.title like ? or p.description like ?)'; args += ['%'+term+'%','%'+term+'%']
      if cat:sql+=' and cat.name=?';args.append(cat)
      rows=c.execute(sql+' order by p.id desc',args).fetchall(); opts=''.join(f'<option {"selected" if x["name"]==cat else ""}>{esc(x["name"])}</option>' for x in c.execute('select name from categories'))
      self.page('Marketplace',f'<main class="wrap"><div class="eyebrow" style="color:#6658e8">THE MARKETPLACE</div><h1>Find your next favourite.</h1><form class="row" method="get"><input name="q" placeholder="Search digital products..." value="{esc(term)}" style="flex:1;padding:13px;border:1px solid #dfe2ec;border-radius:10px"><select name="category" style="padding:13px;border:1px solid #dfe2ec;border-radius:10px"><option value="">All categories</option>{opts}</select><button class="btn">Search</button></form><div class="sectionhead"><h2>{len(rows)} products</h2></div><section class="grid">{"".join(self.card(x) for x in rows) or "<p>No products found.</p>"}</section></main>')
    elif path.startswith('/product/'):
      pid=path.split('/')[-1]
      x=c.execute('select p.*,cat.name category from products p left join categories cat on cat.id=p.category_id where p.id=?',(pid,)).fetchone()
      if not x:self.send('Not found',404);return
      self.page(x['title'],f'<main class="wrap"><div class="panel"><div class="cover">{esc(x["cover"])}</div><span class="tag">{esc(x["category"])}</span><h1>{esc(x["title"])}</h1><p class="muted">{esc(x["description"])}</p><div class="row"><span class="price">{money(x["price"])}</span><form method="post" action="/buy"><input type="hidden" name="product_id" value="{x["id"]}"><button class="btn">Buy now</button></form></div><p class="muted">Digital download · Secure demo checkout · Instant order record</p></div></main>')
    elif path in ['/login','/register']:
      reg=path=='/register'; fields='<div class="field"><label>Full name</label><input name="name" required maxlength="80"></div>' if reg else ''
      self.page('Create account' if reg else 'Login',f'<main class="wrap"><form class="panel" method="post"><h1>{"Create your account" if reg else "Welcome back"}</h1><p class="muted">{ "Join PixelMarket to discover digital products." if reg else "Sign in to continue to your marketplace."}</p>{fields}<div class="field"><label>Email</label><input name="email" type="email" required maxlength="150"></div><div class="field"><label>Password</label><input name="password" type="password" required minlength="8"></div><button class="btn">{"Create account" if reg else "Sign in"}</button><p class="muted">{"Already registered? <a href='/login'>Login</a>" if reg else "New here? <a href='/register'>Create an account</a>"}</p></form></main>')
    elif path=='/orders':
      if not u:self.redirect('/login');return
      rows=c.execute('select * from orders where user_id=? order by id desc',(u['id'],)).fetchall(); body=''.join(f'<tr><td>#{x["id"]}</td><td>{esc(x["created_at"])}</td><td>{money(x["total"])}</td><td><span class="tag">{esc(x["status"])}</span></td></tr>' for x in rows)
      self.page('My orders',f'<main class="wrap"><h1>My orders</h1><table class="table"><tr><th>Order</th><th>Date</th><th>Total</th><th>Status</th></tr>{body or "<tr><td colspan=4>No orders yet.</td></tr>"}</table></main>')
    elif path=='/admin':
      if not u or u['role']!='admin':self.send('Forbidden',403);return
      rows=c.execute('select p.*,cat.name category from products p left join categories cat on cat.id=p.category_id order by p.id desc').fetchall(); body=''.join(f'<tr><td>{esc(x["title"])}</td><td>{money(x["price"])}</td><td>{esc(x["category"])}</td><td><form method="post" action="/delete"><input type="hidden" name="id" value="{x["id"]}"><button class="btn light">Delete</button></form></td></tr>' for x in rows)
      cats=''.join(f'<option value="{x["id"]}">{esc(x["name"])}</option>' for x in c.execute('select * from categories'))
      self.page('Admin dashboard',f'<main class="wrap"><h1>Admin dashboard</h1><div class="stats"><div class="stat">Products<strong>{c.execute("select count(*) n from products").fetchone()["n"]}</strong></div><div class="stat">Customers<strong>{c.execute("select count(*) n from users where role=\'customer\'").fetchone()["n"]}</strong></div><div class="stat">Orders<strong>{c.execute("select count(*) n from orders").fetchone()["n"]}</strong></div></div><div class="panel" style="max-width:none;margin-top:24px"><h2>Add product</h2><form method="post" action="/add"><div class="field"><label>Title</label><input name="title" required maxlength="120"></div><div class="field"><label>Description</label><textarea name="description" required></textarea></div><div class="row"><div class="field" style="flex:1"><label>Price (USD)</label><input name="price" type="number" min="0" step="0.01" required></div><div class="field" style="flex:1"><label>Category</label><select name="category_id">{cats}</select></div></div><button class="btn">Add product</button></form></div><h2>Manage products</h2><table class="table"><tr><th>Product</th><th>Price</th><th>Category</th><th>Action</th></tr>{body}</table></main>')
    else:self.send('Not found',404)
    c.close()
 def card(self,x): return f'<article class="product"><a href="/product/{x["id"]}"><div class="cover">{esc(x["cover"])}</div><span class="tag">{esc(x["category"] or "Digital")}</span><h3>{esc(x["title"])}</h3></a><p>{esc(x["description"])}</p><div class="row"><span class="price">{money(x["price"])}</span><a class="btn light" href="/product/{x["id"]}">View product</a></div></article>'
 def do_POST(self):
    path=urlparse(self.path).path; f=self.form(); c=db(); u=self.user()
    if path=='/register':
      name=f.get('name','').strip(); email=f.get('email','').strip().lower(); pw=f.get('password','')
      if len(name)<2 or not re.fullmatch(r'[^@]+@[^@]+\.[^@]+',email) or len(pw)<8:self.page('Register','<main class="wrap"><div class="panel error">Please enter a valid name, email and password (at least 8 characters).</div><a href="/register">Try again</a></main>');return
      try:c.execute('insert into users(name,email,password_hash) values(?,?,?)',(name,email,pw_hash(pw)));c.commit();uid=c.execute('select id from users where email=?',(email,)).fetchone()['id']; self.redirect('/',{'Set-Cookie':f'session={signed(str(uid))}; Path=/; HttpOnly; SameSite=Lax'});return
      except sqlite3.IntegrityError:self.page('Register','<main class="wrap"><div class="panel error">Email already registered.</div><a href="/register">Try again</a></main>');return
    elif path=='/login':
      x=c.execute('select * from users where email=?',(f.get('email','').lower(),)).fetchone()
      if x and pw_ok(f.get('password',''),x['password_hash']):self.redirect('/',{'Set-Cookie':f'session={signed(str(x["id"]))}; Path=/; HttpOnly; SameSite=Lax'});return
      self.page('Login','<main class="wrap"><div class="panel error">Invalid email or password.</div><a href="/login">Try again</a></main>');return
    elif path=='/buy':
      if not u:self.redirect('/login');return
      x=c.execute('select * from products where id=?',(f.get('product_id'),)).fetchone()
      if not x:self.send('Product not found',404);return
      ref='TEST-'+secrets.token_hex(5).upper(); cur=c.execute('insert into orders(user_id,total,status,payment_ref) values(?,?,?,?)',(u['id'],x['price'],'PAID_TEST',ref)); oid=cur.lastrowid;c.execute('insert into order_items(order_id,product_id,price) values(?,?,?)',(oid,x['id'],x['price']));c.commit()
      self.page('Order confirmed',f'<main class="wrap"><div class="panel"><div class="eyebrow" style="color:#16864e">ORDER CONFIRMED · TEST MODE</div><h1>Thank you for your purchase.</h1><p>Your demo order <b>#{oid}</b> has been recorded.</p><p>Payment reference: <b>{ref}</b></p><p class="muted">No real payment was collected. This project uses a simulated test checkout.</p><a class="btn" href="/orders">View my orders</a></div></main>');return
    elif path=='/add':
      if not u or u['role']!='admin':self.send('Forbidden',403);return
      try:
        title=f.get('title','').strip(); desc=f.get('description','').strip(); price=float(f.get('price','-1')); cat=int(f.get('category_id','1'))
        if not title or not desc or price<0:raise ValueError()
        c.execute('insert into products(title,description,price,category_id) values(?,?,?,?)',(title,desc,price,cat));c.commit();self.redirect('/admin');return
      except:self.page('Admin','<main class="wrap"><div class="panel error">Invalid product details.</div><a href="/admin">Back</a></main>');return
    elif path=='/delete':
      if not u or u['role']!='admin':self.send('Forbidden',403);return
      try:c.execute('delete from products where id=?',(int(f.get('id','0')),));c.commit()
      except sqlite3.IntegrityError:self.page('Admin','<main class="wrap"><div class="panel error">Cannot delete a product that is part of an order.</div><a href="/admin">Back</a></main>');return
      self.redirect('/admin');return
    self.send('Not found',404)

if __name__=='__main__':
 init_db(); print('PixelMarket running at http://127.0.0.1:8000'); HTTPServer(('0.0.0.0',8000),Handler).serve_forever()
