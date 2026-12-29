import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_bcrypt import Bcrypt
from pymongo import MongoClient
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'local-demo-change-before-deployment')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
bcrypt = Bcrypt(app)
client = MongoClient(os.environ.get('MONGO_URI', 'mongodb://localhost:27017/'), serverSelectionTimeoutMS=5000)
db = client['autopulse']
admins, customers, vehicles, service_jobs = [db[n] for n in ('admins','customers','vehicles','service_jobs')]
UPLOAD = Path(__file__).parent / 'uploads'
UPLOAD.mkdir(exist_ok=True)

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register')
def register():
    return render_template('admin_register.html')

@app.post('/register_admin')
def register_admin():
    f = request.form
    if not all(f.get(k, '').strip() for k in ('name','username','email','phone','password','confirm_password')):
        flash('Complete all fields.'); return redirect(url_for('register'))
    if f['password'] != f['confirm_password']:
        flash('Passwords do not match.'); return redirect(url_for('register'))
    if admins.find_one({'username': f['username'].strip()}):
        flash('Username already exists.'); return redirect(url_for('register'))
    admins.insert_one({'fullname': f['name'], 'username': f['username'].strip(), 'email': f['email'], 'phone': f['phone'], 'password': bcrypt.generate_password_hash(f['password']).decode('utf-8'), 'created_at': datetime.utcnow()})
    flash('Registration successful.'); return redirect(url_for('login'))

@app.route('/login')
def login():
    return render_template('admin_login.html')

@app.post('/login_admin')
def login_admin():
    admin = admins.find_one({'username': request.form.get('username', '').strip()})
    if admin and bcrypt.check_password_hash(admin['password'], request.form.get('password', '')):
        session.clear(); session['admin_logged_in'] = True; session['admin_username'] = admin['username']
        return redirect(url_for('customer_page'))
    flash('Invalid username or password.'); return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.clear(); return redirect(url_for('login'))

@app.route('/customer')
def customer_page():
    if not session.get('admin_logged_in'): return redirect(url_for('login'))
    return render_template('customer.html')

@app.post('/save_customer')
def save_customer():
    if not session.get('admin_logged_in'): return redirect(url_for('login'))
    f = request.form
    keys = ('customer_name','phone','email','address','vehicle_number','company','model','color','year','fuel_type','mileage')
    if not all(f.get(k, '').strip() for k in keys):
        flash('Complete all customer and vehicle fields.'); return redirect(url_for('customer_page'))
    cid = uuid.uuid4().hex
    vid = uuid.uuid4().hex
    image = request.files.get('image'); image_name = None
    if image and image.filename:
        ext = Path(secure_filename(image.filename)).suffix.lower()
        if ext not in {'.jpg','.jpeg','.png','.webp'}:
            flash('Use a JPG, PNG or WebP image.'); return redirect(url_for('customer_page'))
        image_name = uuid.uuid4().hex + ext
        image.save(UPLOAD / image_name)
    customers.insert_one({'_id': cid, 'name': f['customer_name'], 'phone': f['phone'], 'email': f['email'], 'address': f['address'], 'created_at': datetime.utcnow()})
    vehicles.insert_one({'_id': vid, 'customer_id': cid, **{k:f[k] for k in ('vehicle_number','company','model','color','year','fuel_type','mileage')}, 'image': image_name, 'created_at': datetime.utcnow()})
    session['current_customer'] = cid; session['current_vehicle'] = vid
    return redirect(url_for('admin_parts'))

@app.route('/admin_parts')
def admin_parts():
    if not session.get('admin_logged_in'): return redirect(url_for('login'))
    customer = customers.find_one({'_id': session.get('current_customer')})
    vehicle = vehicles.find_one({'_id': session.get('current_vehicle'), 'customer_id': session.get('current_customer')})
    if not customer or not vehicle: return redirect(url_for('customer_page'))
    return render_template('admin_part_portal.html', customer=customer, vehicle=vehicle)

@app.post('/save_parts')
def save_parts():
    if not session.get('admin_logged_in'): return redirect(url_for('login'))
    cid, vid = session.get('current_customer'), session.get('current_vehicle')
    customer = customers.find_one({'_id': cid})
    vehicle = vehicles.find_one({'_id': vid, 'customer_id': cid})
    if not customer or not vehicle: return redirect(url_for('customer_page'))
    try:
        parts = json.loads(request.form.get('parts_json', '[]'))
        if not isinstance(parts, list): raise ValueError()
        labour = float(request.form.get('labour') or 0); discount = float(request.form.get('discount') or 0)
        subtotal = sum(int(p['quantity']) * float(p['unit_price']) for p in parts)
        if labour < 0 or discount < 0 or any(int(p['quantity']) <= 0 or float(p['unit_price']) < 0 for p in parts): raise ValueError()
        gst = round((subtotal + labour) * .18); total = max(0, subtotal + labour + gst - discount)
    except (ValueError, TypeError, KeyError):
        flash('Invalid parts or charges.'); return redirect(url_for('admin_parts'))
    job_id = uuid.uuid4().hex
    service_jobs.insert_one({'_id': job_id, 'customer_id': cid, 'vehicle_id': vid, 'customer_name': customer['name'], 'vehicle_number': vehicle['vehicle_number'], 'mechanic': request.form.get('mechanic'), 'status': request.form.get('status'), 'parts': parts, 'labour': labour, 'gst': gst, 'discount': discount, 'grand_total': total, 'created_by': session['admin_username'], 'created_at': datetime.utcnow()})
    session.pop('current_customer', None); session.pop('current_vehicle', None)
    return render_template('saved.html', job_id=job_id, total=total)

if __name__ == '__main__':
    app.run(debug=False)
