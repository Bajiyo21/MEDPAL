import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import db, User, FaceEncoding, Appointment, Medication, MedicalRecord
import face_auth
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'medpal-secret-key-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Routes ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        name = request.form.get('name')
        face_data = request.form.get('face_data')

        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('Email already registered', 'danger')
            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(password)
        new_user = User(email=email, password=hashed_pw, name=name)
        
        if face_data:
            encoding = face_auth.get_face_encoding(face_data)
            if encoding is not None:
                db.session.add(new_user)
                db.session.commit()
                face_enc = FaceEncoding(encoding=encoding, user_id=new_user.id)
                db.session.add(face_enc)
                db.session.commit()
                flash('Registration successful with Face ID!', 'success')
                return redirect(url_for('login'))
            else:
                flash('Face not detected. Please try again or skip face capture.', 'warning')
        else:
            db.session.add(new_user)
            db.session.commit()
            flash('Registration successful!', 'success')
            return redirect(url_for('login'))
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Login failed. Check email and password.', 'danger')
    return render_template('login.html')

@app.route('/login-face', methods=['POST'])
def login_face():
    data = request.get_json()
    face_data = data.get('face_data')
    
    # Iterate over all users who have a registered face encoding
    # In a production app with many users, this would be optimized (e.g., using a vector database)
    users_with_faces = User.query.join(FaceEncoding).all()
    
    for user in users_with_faces:
        if user.face_encoding:
            match = face_auth.compare_faces(user.face_encoding.encoding, face_data)
            if match:
                login_user(user)
                return jsonify({'success': True, 'redirect': url_for('dashboard')})
    
    return jsonify({'success': False, 'message': 'Face not recognized.'})

@app.route('/dashboard')
@login_required
def dashboard():
    appointments = Appointment.query.filter_by(user_id=current_user.id).all()
    medications = Medication.query.filter_by(user_id=current_user.id).all()
    records = MedicalRecord.query.filter_by(user_id=current_user.id).all()
    return render_template('dashboard.html', appointments=appointments, medications=medications, records=records)

@app.route('/appointments', methods=['GET', 'POST'])
@login_required
def appointments():
    if request.method == 'POST':
        date = request.form.get('date')
        doctor = request.form.get('doctor')
        notes = request.form.get('notes')
        new_app = Appointment(date=date, doctor_name=doctor, notes=notes, user_id=current_user.id)
        db.session.add(new_app)
        db.session.commit()
        flash('Appointment added!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('appointments.html')

@app.route('/medications', methods=['GET', 'POST'])
@login_required
def medications():
    if request.method == 'POST':
        name = request.form.get('name')
        dosage = request.form.get('dosage')
        frequency = request.form.get('frequency')
        new_med = Medication(name=name, dosage=dosage, frequency=frequency, user_id=current_user.id)
        db.session.add(new_med)
        db.session.commit()
        flash('Medication added!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('medications.html')

@app.route('/records', methods=['GET', 'POST'])
@login_required
def records():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        file = request.files.get('file')
        
        filename = None
        if file:
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            
        new_rec = MedicalRecord(title=title, description=description, file_path=filename, user_id=current_user.id)
        db.session.add(new_rec)
        db.session.commit()
        flash('Medical record uploaded!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('records.html')

@app.route('/setup-biometrics', methods=['GET', 'POST'])
@login_required
def setup_biometrics():
    if request.method == 'POST':
        # Handle Face Capture (existing)
        face_data = request.form.get('face_data')
        if face_data:
            encoding = face_auth.get_face_encoding(face_data)
            if encoding is not None:
                if current_user.face_encoding:
                    db.session.delete(current_user.face_encoding)
                face_enc = FaceEncoding(encoding=encoding, user_id=current_user.id)
                db.session.add(face_enc)
                db.session.commit()
                flash('Biometric data updated successfully!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Face not detected. Please try again.', 'warning')
        
        # Handle Fingerprint Capture (Simulated)
        fingerprint_ready = request.form.get('fingerprint_ready')
        if fingerprint_ready == 'true':
            current_user.has_fingerprint = True
            db.session.commit()
            flash('Fingerprint registered successfully (Simulation)!', 'success')
            return redirect(url_for('dashboard'))

    return render_template('setup_biometrics.html')

@app.route('/login-fingerprint', methods=['POST'])
def login_fingerprint():
    # Simulation: Find the first user who has enabled fingerprint login
    user = User.query.filter_by(has_fingerprint=True).first()
    
    if user:
        login_user(user)
        return jsonify({'success': True, 'redirect': url_for('dashboard')})
    
    return jsonify({'success': False, 'message': 'No user with fingerprint registered (Simulation).'})

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    # Attempt to start ngrok tunnel for mobile access
    try:
        from pyngrok import ngrok, conf
        # Set the region to default or whatever is appropriate, usually 'us' is fine
        # conf.get_default().region = "us" 
        
        # Open a HTTP tunnel on the default port 5000
        # This returns a public HTTPS URL like https://<random>.ngrok-free.app
        public_url = ngrok.connect(5000).public_url
        print(f"\n * ngrok tunnel \"{public_url}\" -> \"http://127.0.0.1:5000\"")
        print(f" * Share this URL to access the app from your mobile device.\n")
    except ImportError:
        print("\n * 'pyngrok' not found. Install it with 'pip install pyngrok' to get a public HTTPS URL.")
    except Exception as e:
        print(f"\n * Could not start ngrok: {e}")

    app.run(host='0.0.0.0', debug=True)
