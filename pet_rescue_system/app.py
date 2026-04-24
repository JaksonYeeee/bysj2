from flask import Flask, render_template, request, redirect, url_for, session, flash
from functools import wraps
import sqlite3
from datetime import datetime
import hashlib
import random
import re
import os
import os
from werkzeug.utils import secure_filename

# 图片上传配置
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app = Flask(__name__)
app.secret_key = 'pet_rescue_secret_key_2026_secure'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 限制上传文件大小为16MB

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS




def init_db():
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        real_name TEXT NOT NULL,
        phone TEXT NOT NULL,
        address TEXT,
        user_type TEXT NOT NULL,
        id_card TEXT,
        status TEXT DEFAULT 'active',
        register_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS rescue_stations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        station_name TEXT NOT NULL,
        station_address TEXT NOT NULL,
        station_phone TEXT NOT NULL,
        description TEXT,
        license_no TEXT,
        rating REAL DEFAULT 5.0,
        rescue_count INTEGER DEFAULT 0,
        adopt_count INTEGER DEFAULT 0,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS pets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pet_no TEXT UNIQUE NOT NULL,
        station_id INTEGER NOT NULL,
        pet_name TEXT NOT NULL,
        pet_type TEXT NOT NULL,
        breed TEXT NOT NULL,
        age INTEGER,
        age_month INTEGER DEFAULT 0,
        gender TEXT,
        size TEXT,
        color TEXT,
        health_status TEXT,
        vaccination TEXT,
        sterilization TEXT DEFAULT '未知',
        personality TEXT,
        description TEXT,
        image_url TEXT,
        rescue_story TEXT,
        status TEXT DEFAULT 'available',
        rescue_date DATE,
        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (station_id) REFERENCES rescue_stations(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS adopt_applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_no TEXT UNIQUE NOT NULL,
        pet_id INTEGER NOT NULL,
        applicant_id INTEGER NOT NULL,
        station_id INTEGER NOT NULL,
        apply_reason TEXT,
        home_type TEXT,
        has_experience TEXT,
        has_other_pets TEXT,
        family_agree TEXT,
        application_status TEXT DEFAULT 'pending',
        review_comment TEXT,
        interview_date DATETIME,
        adopt_date DATE,
        reject_reason TEXT,
        rating INTEGER,
        review TEXT,
        interview_status TEXT DEFAULT 'pending',
        apply_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (pet_id) REFERENCES pets(id),
        FOREIGN KEY (applicant_id) REFERENCES users(id),
        FOREIGN KEY (station_id) REFERENCES rescue_stations(id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS visit_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        application_id INTEGER NOT NULL,
        station_id INTEGER NOT NULL,
        visit_date DATE NOT NULL,
        visit_type TEXT NOT NULL,
        pet_condition TEXT,
        adopter_feedback TEXT,
        visit_result TEXT,
        next_visit_date DATE,
        staff_name TEXT,
        remarks TEXT,
        create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (application_id) REFERENCES adopt_applications(id),
        FOREIGN KEY (station_id) REFERENCES rescue_stations(id)
    )''')

    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        c.execute("INSERT INTO users (username, password, real_name, phone, user_type) VALUES (?, ?, ?, ?, ?)",
                  ('admin', hashlib.md5('admin123'.encode()).hexdigest(), '系统管理员', '13800000000', 'admin'))
        c.execute("INSERT INTO users (username, password, real_name, phone, address, user_type, id_card) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  ('adopter1', hashlib.md5('123456'.encode()).hexdigest(), '张爱心', '13811111111', '北京市朝阳区xxx小区', 'adopter', '110101199001011234'))
        c.execute("INSERT INTO users (username, password, real_name, phone, address, user_type, id_card) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  ('station1', hashlib.md5('123456'.encode()).hexdigest(), '阳光救助站', '13911111111', '北京市海淀区', 'station', '110101199001011235'))
        station_user_id = c.lastrowid
        c.execute('''INSERT INTO rescue_stations (user_id, station_name, station_address, station_phone, description, license_no)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (station_user_id, '阳光动物救助站', '北京市海淀区宠物救助中心8号', '010-12345678', '致力于救助流浪动物，为它们找到温暖的家', 'RESCUE2024001'))
        station1_id = c.lastrowid

        c.execute("INSERT INTO users (username, password, real_name, phone, address, user_type, id_card) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  ('station2', hashlib.md5('123456'.encode()).hexdigest(), '爱心小院', '13922222222', '上海市闵行区', 'station', '310101199002011236'))
        station_user_id2 = c.lastrowid
        c.execute('''INSERT INTO rescue_stations (user_id, station_name, station_address, station_phone, description, license_no)
                     VALUES (?, ?, ?, ?, ?, ?)''',
                  (station_user_id2, '爱心小院救助站', '上海市闵行区虹桥路100号', '021-87654321', '专注猫咪救助，给猫咪一个家', 'RESCUE2024002'))
        station2_id = c.lastrowid

        pets_data = [
            ('PET2024001', station1_id, '小黑', '狗狗', '中华田园犬', 2, 3, '公', '中型', '黑色', '健康', '已接种', '已绝育', '活泼好动，亲人', '黑色短毛，眼神温柔', '在小区门口发现，当时受伤现已康复'),
            ('PET2024002', station1_id, '花花', '猫猫', '橘猫', 1, 6, '母', '小型', '橘色', '健康', '已接种', '已绝育', '温顺粘人，喜欢蹭人', '橘色条纹，圆脸可爱', '被遗弃在公园，救助时很瘦弱'),
            ('PET2024003', station1_id, '小白', '狗狗', '萨摩耶', 3, 0, '公', '大型', '白色', '良好', '已接种', '未绝育', '活泼开朗，爱笑', '白色长毛，笑容治愈', '主人搬家遗弃'),
            ('PET2024004', station2_id, '咪咪', '猫猫', '英短蓝猫', 2, 1, '母', '小型', '灰色', '健康', '已接种', '已绝育', '安静优雅，喜欢独处', '灰色短毛，眼睛圆圆', '流浪时被救助'),
            ('PET2024005', station2_id, '旺财', '狗狗', '金毛', 1, 8, '公', '大型', '金色', '健康', '已接种', '未绝育', '温顺聪明，喜欢玩耍', '金色长毛，性格超好', '被遗弃在高速服务区'),
            ('PET2024006', station1_id, '小灰', '猫猫', '狸花猫', 0, 8, '公', '小型', '灰色', '健康', '部分接种', '未绝育', '好奇活泼，爱探险', '灰色条纹，非常机灵', '在车库发现的一窝小猫'),
        ]
        for pet in pets_data:
            c.execute('''INSERT INTO pets (pet_no, station_id, pet_name, pet_type, breed, age, age_month,
                         gender, size, color, health_status, vaccination, sterilization, personality,
                         description, rescue_story, status, rescue_date)
                         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                      (pet[0], pet[1], pet[2], pet[3], pet[4], pet[5], pet[6], pet[7], pet[8], pet[9],
                       pet[10], pet[11], pet[12], pet[13], pet[14], pet[15], 'available', datetime.now().strftime('%Y-%m-%d')))

    conn.commit()
    conn.close()


def validate_id_card(id_card):
    pattern = r'^[1-9]\d{5}(18|19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]$'
    return re.match(pattern, id_card) is not None


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('请先登录', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def role_required(roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if session.get('user_type') not in roles:
                flash('权限不足', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@app.route('/')
def index():
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()

    # 最新待领养宠物
    pets = c.execute('''SELECT p.id, p.pet_no, p.pet_name, p.pet_type, p.breed, p.age, p.age_month,
                           p.gender, p.color, p.health_status, p.personality, p.status, p.image_url,
                           s.station_name
                    FROM pets p JOIN rescue_stations s ON p.station_id = s.id
                    WHERE p.status='available'
                    ORDER BY p.create_time DESC LIMIT 6''').fetchall()

    # 最新领养案例（最近3个成功领养）
    adopted_cases = c.execute('''SELECT p.pet_name, p.pet_type, p.breed, p.image_url,
                                        a.adopt_date, s.station_name
                                 FROM adopt_applications a
                                 JOIN pets p ON a.pet_id = p.id
                                 JOIN rescue_stations s ON a.station_id = s.id
                                 WHERE a.application_status='completed'
                                 ORDER BY a.adopt_date DESC
                                 LIMIT 3''').fetchall()
    # 调试：打印查询结果
    print("=== 最新领养案例 ===")
    for case in adopted_cases:
     print(f"名称: {case[0]}, 图片: {case[3]}, 领养日期: {case[4]}")

    stats = {
        'total_pets': c.execute("SELECT COUNT(*) FROM pets WHERE status='available'").fetchone()[0],
        'total_adopted': c.execute("SELECT COUNT(*) FROM adopt_applications WHERE application_status='completed'").fetchone()[0],
        'total_stations': c.execute("SELECT COUNT(*) FROM rescue_stations").fetchone()[0]
    }

    conn.close()
    return render_template('index.html', pets=pets, stats=stats, adopted_cases=adopted_cases)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = hashlib.md5(request.form['password'].encode()).hexdigest()
        real_name = request.form['real_name']
        phone = request.form['phone']
        address = request.form.get('address', '')
        user_type = request.form['user_type']
        id_card = request.form.get('id_card', '')

        if user_type in ['adopter', 'station']:
            if not id_card:
                flash('领养人和救助站必须填写身份证号', 'danger')
                return render_template('register.html')
            if not validate_id_card(id_card):
                flash('身份证号格式不正确', 'danger')
                return render_template('register.html')

        conn = sqlite3.connect('pet_rescue.db')
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (username, password, real_name, phone, address, user_type, id_card) VALUES (?, ?, ?, ?, ?, ?, ?)",
                      (username, password, real_name, phone, address, user_type, id_card))
            user_id = c.lastrowid

            if user_type == 'station':
                station_name = request.form['station_name']
                station_address = request.form['station_address']
                station_phone = request.form['station_phone']
                description = request.form.get('description', '')
                license_no = request.form.get('license_no', '')
                c.execute('''INSERT INTO rescue_stations (user_id, station_name, station_address, station_phone, description, license_no)
                             VALUES (?, ?, ?, ?, ?, ?)''',
                          (user_id, station_name, station_address, station_phone, description, license_no))

            conn.commit()
            flash('注册成功，请登录', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('用户名已存在', 'danger')
        finally:
            conn.close()
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = hashlib.md5(request.form['password'].encode()).hexdigest()
        conn = sqlite3.connect('pet_rescue.db')
        c = conn.cursor()
        user = c.execute("SELECT id, username, real_name, user_type, status FROM users WHERE username=? AND password=?",
                         (username, password)).fetchone()
        conn.close()

        if user:
            if user[4] != 'active':
                flash('账号已被禁用', 'danger')
            else:
                session['user_id'] = user[0]
                session['username'] = user[1]
                session['real_name'] = user[2]
                session['user_type'] = user[3]

                if user[3] == 'station':
                    conn = sqlite3.connect('pet_rescue.db')
                    c = conn.cursor()
                    station = c.execute("SELECT id, station_name FROM rescue_stations WHERE user_id=?", (user[0],)).fetchone()
                    if station:
                       session['station_id'] = station[0]
                       session['station_name'] = station[1]  # 添加这一行
                    conn.close()

                flash(f'欢迎回来，{user[2]}！', 'success')
                return redirect(url_for('index'))
        else:
            flash('用户名或密码错误', 'danger')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('已退出登录', 'info')
    return redirect(url_for('index'))

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    conn = sqlite3.connect('pet_rescue.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    if request.method == 'POST':
        # 管理员不修改手机号和地址
        if session['user_type'] == 'admin':
            phone = None
            address = None
        else:
            phone = request.form['phone']
            address = request.form.get('address', '')
        
        new_password = request.form.get('new_password', '')
        
        # 修改用户名（所有用户都可以）
        new_username = request.form['username']
        if new_username != session['username']:
            existing = c.execute("SELECT id FROM users WHERE username=?", (new_username,)).fetchone()
            if existing:
                flash('用户名已存在', 'danger')
                conn.close()
                return redirect(url_for('index'))
            c.execute("UPDATE users SET username=? WHERE id=?", (new_username, session['user_id']))
            session['username'] = new_username
            flash('用户名已更新', 'success')
            conn.commit()
            conn.close()
            return redirect(url_for('index'))
        
        if new_password:
    # 密码强度验证
            import re
            has_letter = bool(re.search(r'[A-Za-z]', new_password))
            has_number = bool(re.search(r'\d', new_password))
            has_symbol = bool(re.search(r'[!@#$%^&*]', new_password))
            types_count = sum([has_letter, has_number, has_symbol])
    
            if len(new_password) < 6 or len(new_password) > 10:
                flash('密码长度必须为6-10位', 'danger')
                conn.close()
                return redirect(url_for('profile'))
            if types_count < 2:
                flash('密码必须包含字母、数字、符号中的至少两种', 'danger')
                conn.close()
                return redirect(url_for('profile'))
    
            hashed_password = hashlib.md5(new_password.encode()).hexdigest()
            if session['user_type'] == 'admin':
                c.execute("UPDATE users SET password=? WHERE id=?",
                          (hashed_password, session['user_id']))
            else:
                c.execute("UPDATE users SET phone=?, address=?, password=? WHERE id=?",
                          (phone, address, hashed_password, session['user_id']))
            flash('个人信息已更新，密码已修改', 'success')
        else:
            if session['user_type'] != 'admin':
                c.execute("UPDATE users SET phone=?, address=? WHERE id=?",
                          (phone, address, session['user_id']))
            flash('个人信息已更新', 'success')
        
        conn.commit()
        conn.close()
        return redirect(url_for('index'))
    
    user = c.execute("SELECT * FROM users WHERE id=?", (session['user_id'],)).fetchone()
    conn.close()
    
    return render_template('profile.html', user=user)

@app.route('/pets')
def pets():
    pet_type = request.args.get('pet_type', '')
    breed = request.args.get('breed', '')
    age_min = request.args.get('age_min', '')
    age_max = request.args.get('age_max', '')
    my_pets_only = request.args.get('my_pets_only', '')  # 新增
    
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()

    query = '''SELECT p.id, p.pet_no, p.pet_name, p.pet_type, p.breed, p.age, p.age_month,
                      p.gender, p.color, p.health_status, p.personality, p.status, p.image_url,
                      s.station_name
               FROM pets p JOIN rescue_stations s ON p.station_id = s.id
               WHERE p.status IN ('available', 'pending') '''
    params = []

    if pet_type:
        query += " AND p.pet_type = ?"
        params.append(pet_type)
    if breed:
        query += " AND p.breed LIKE ?"
        params.append(f'%{breed}%')
    if age_min:
        query += " AND p.age >= ?"
        params.append(int(age_min))
    if age_max:
        query += " AND p.age <= ?"
        params.append(int(age_max))
    
    # 新增：只看本救助站的宠物
    if my_pets_only and session.get('user_type') == 'station':
        query += " AND p.station_id = ?"
        params.append(session['station_id'])

    query += " ORDER BY p.create_time DESC"

    pets_list = c.execute(query, params).fetchall()
    breeds = c.execute("SELECT DISTINCT breed, pet_type FROM pets WHERE status IN ('available', 'pending')").fetchall()

    conn.close()
    return render_template('pets.html', pets=pets_list, breeds=breeds,
                          selected_type=pet_type, selected_breed=breed,
                          age_min=age_min, age_max=age_max,
                          my_pets_only=my_pets_only)  # 新增


@app.route('/pet/<int:pet_id>')
def pet_detail(pet_id):
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()

    pet = c.execute('''SELECT p.*, s.station_name, s.station_address, s.station_phone, s.description, s.rating
                       FROM pets p JOIN rescue_stations s ON p.station_id = s.id
                       WHERE p.id=?''', (pet_id,)).fetchone()

    conn.close()
    
    if pet:
        return render_template('pet_detail.html', pet=pet)
    
    flash('宠物不存在', 'danger')
    return redirect(url_for('pets'))


@app.route('/add_pet', methods=['GET', 'POST'])
@login_required
@role_required(['station'])
def add_pet():
    if request.method == 'POST':
        pet_no = f"PET{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(100, 999)}"
        pet_name = request.form['pet_name']
        pet_type = request.form['pet_type']
        breed = request.form['breed']
        age = int(request.form.get('age', 0))
        age_month = int(request.form.get('age_month', 0))
        gender = request.form['gender']
        size = request.form['size']
        color = request.form['color']
        health_status = request.form['health_status']
        vaccination = request.form['vaccination']
        sterilization = request.form['sterilization']
        personality = request.form['personality']
        description = request.form['description']
        rescue_story = request.form['rescue_story']
        
        # 处理图片上传
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(f"{pet_no}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_url = f"/{app.config['UPLOAD_FOLDER']}/{filename}"
        
        conn = sqlite3.connect('pet_rescue.db')
        c = conn.cursor()
        c.execute('''INSERT INTO pets (pet_no, station_id, pet_name, pet_type, breed, age, age_month,
                     gender, size, color, health_status, vaccination, sterilization, personality,
                     description, image_url, rescue_story, status, rescue_date)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (pet_no, session['station_id'], pet_name, pet_type, breed, age, age_month,
                   gender, size, color, health_status, vaccination, sterilization, personality,
                   description, image_url, rescue_story, 'available', datetime.now().strftime('%Y-%m-%d')))

        c.execute("UPDATE rescue_stations SET rescue_count=rescue_count+1 WHERE id=?", (session['station_id'],))
        conn.commit()
        conn.close()

        flash('宠物信息添加成功', 'success')
        return redirect(url_for('pets'))

    return render_template('add_pet.html')

@app.route('/edit_pet/<int:pet_id>', methods=['GET', 'POST'])
@login_required
@role_required(['station'])
def edit_pet(pet_id):
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()
    
    # 获取宠物信息，同时验证是否是当前救助站的宠物
    pet = c.execute('''SELECT * FROM pets WHERE id=? AND station_id=?''', 
                    (pet_id, session['station_id'])).fetchone()
    
    if not pet:
        flash('宠物不存在或无权限编辑', 'danger')
        conn.close()
        return redirect(url_for('pets'))
    
    # 已领养或申请中的宠物不可编辑
    if pet[18] == 'adopted' or pet[18] == 'pending':
       flash('已领养或申请中的宠物不可编辑', 'danger')
       conn.close()
       return redirect(url_for('pet_detail', pet_id=pet_id))
    
    if request.method == 'POST':
        pet_name = request.form['pet_name']
        pet_type = request.form['pet_type']
        breed = request.form['breed']
        age = int(request.form.get('age', 0))
        age_month = int(request.form.get('age_month', 0))
        gender = request.form['gender']
        size = request.form['size']
        color = request.form['color']
        health_status = request.form['health_status']
        vaccination = request.form['vaccination']
        sterilization = request.form['sterilization']
        personality = request.form['personality']
        description = request.form['description']
        rescue_story = request.form['rescue_story']
        
        # 处理图片上传
        image_url = pet[16]
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename:
                from werkzeug.utils import secure_filename
                filename = secure_filename(f"{pet[1]}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_url = f"/{app.config['UPLOAD_FOLDER']}/{filename}"
        
        c.execute('''UPDATE pets SET 
                     pet_name=?, pet_type=?, breed=?, age=?, age_month=?,
                     gender=?, size=?, color=?, health_status=?, vaccination=?,
                     sterilization=?, personality=?, description=?, rescue_story=?, image_url=?
                     WHERE id=? AND station_id=?''',
                  (pet_name, pet_type, breed, age, age_month,
                   gender, size, color, health_status, vaccination,
                   sterilization, personality, description, rescue_story, image_url,
                   pet_id, session['station_id']))
        
        conn.commit()
        conn.close()
        flash('宠物信息已更新', 'success')
        return redirect(url_for('pet_detail', pet_id=pet_id))
    
    conn.close()
    return render_template('edit_pet.html', pet=pet)
@app.route('/delete_pet/<int:pet_id>')
@login_required
@role_required(['station'])
def delete_pet(pet_id):
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()
    
    # 检查是否是当前救助站的宠物
    pet = c.execute("SELECT id, status FROM pets WHERE id=? AND station_id=?", 
                    (pet_id, session['station_id'])).fetchone()
    
    if not pet:
        flash('宠物不存在或无权限删除', 'danger')
        conn.close()
        return redirect(url_for('pets'))
    
    # 只有待领养的宠物可以删除
    if pet[1] != 'available':
        flash('只有待领养的宠物可以删除', 'danger')
        conn.close()
        return redirect(url_for('pet_detail', pet_id=pet_id))
    
    # 删除宠物
    c.execute("DELETE FROM pets WHERE id=?", (pet_id,))
    conn.commit()
    conn.close()
    
    flash('宠物已删除', 'success')
    return redirect(url_for('pets'))

@app.route('/apply_adopt/<int:pet_id>', methods=['GET', 'POST'])
@login_required
@role_required(['adopter'])
def apply_adopt(pet_id):
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()
    pet = c.execute("SELECT p.*, s.station_name FROM pets p JOIN rescue_stations s ON p.station_id = s.id WHERE p.id=? AND p.status='available'", (pet_id,)).fetchone()

    if not pet:
        flash('该宠物不可领养', 'danger')
        conn.close()
        return redirect(url_for('pets'))

    if request.method == 'POST':
        application_no = f"APP{datetime.now().strftime('%Y%m%d%H%M%S')}{random.randint(100, 999)}"
        apply_reason = request.form['apply_reason']
        home_type = request.form['home_type']
        has_experience = request.form['has_experience']
        has_other_pets = request.form['has_other_pets']
        family_agree = request.form['family_agree']

        c.execute('''INSERT INTO adopt_applications
                     (application_no, pet_id, applicant_id, station_id, apply_reason, home_type,
                      has_experience, has_other_pets, family_agree)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                  (application_no, pet_id, session['user_id'], pet[2], apply_reason, home_type,
                   has_experience, has_other_pets, family_agree))

        c.execute("UPDATE pets SET status='pending' WHERE id=?", (pet_id,))
        conn.commit()
        conn.close()

        flash('领养申请已提交，请等待救助站审核', 'success')
        return redirect(url_for('my_applications'))

    conn.close()
    return render_template('apply_adopt.html', pet=pet)


@app.route('/my_applications')
@login_required
@role_required(['adopter'])
def my_applications():
    conn = sqlite3.connect('pet_rescue.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    applications = c.execute('''SELECT a.*, p.pet_name, p.pet_type, p.breed, s.station_name
                                FROM adopt_applications a
                                JOIN pets p ON a.pet_id = p.id
                                JOIN rescue_stations s ON a.station_id = s.id
                                WHERE a.applicant_id = ?
                                ORDER BY a.apply_time DESC''', (session['user_id'],)).fetchall()

    conn.close()
    return render_template('my_applications.html', applications=applications)


@app.route('/applications_manage')
@login_required
@role_required(['station'])
def applications_manage():
    conn = sqlite3.connect('pet_rescue.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    applications = c.execute('''SELECT a.*, p.pet_name, p.pet_type, p.breed, u.real_name, u.phone, u.address
                                FROM adopt_applications a
                                JOIN pets p ON a.pet_id = p.id
                                JOIN users u ON a.applicant_id = u.id
                                WHERE a.station_id = ?
                                ORDER BY a.apply_time DESC''', (session['station_id'],)).fetchall()
    
    # 打印调试信息
    print("=== 救助站申请管理查询结果 ===")
    for app in applications:
        print(f"ID: {app['id']}, 状态: {app['application_status']}, interview_status: {app['interview_status']}, 宠物: {app['pet_name']}, 申请人: {app['real_name']}")
    
    conn.close()
    return render_template('applications_manage.html', applications=applications)


@app.route('/update_application/<int:app_id>', methods=['POST'])
@login_required
@role_required(['station'])
def update_application(app_id):
    action = request.form['action']
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()

    application = c.execute("SELECT * FROM adopt_applications WHERE id=?", (app_id,)).fetchone()

    if action == 'approve':
        c.execute("UPDATE adopt_applications SET application_status='approved' WHERE id=?", (app_id,))
        flash('申请已通过，等待完成领养', 'success')
    elif action == 'reject':
        reject_reason = request.form.get('reject_reason', '')
        c.execute("UPDATE adopt_applications SET application_status='rejected', reject_reason=? WHERE id=?",
                  (reject_reason, app_id))
        c.execute("UPDATE pets SET status='available' WHERE id=?", (application[2],))
        flash('申请已拒绝', 'warning')
    elif action == 'interview':
        interview_date = request.form['interview_date']
        c.execute("UPDATE adopt_applications SET application_status='interview', interview_date=?, interview_status='pending' WHERE id=?",
                  (interview_date, app_id))
        flash('已安排面试，等待领养人确认', 'success')
    elif action == 'complete':
        c.execute("UPDATE adopt_applications SET application_status='completed', adopt_date=? WHERE id=?",
                  (datetime.now().strftime('%Y-%m-%d'), app_id))
        c.execute("UPDATE pets SET status='adopted' WHERE id=?", (application[2],))
        c.execute("UPDATE rescue_stations SET adopt_count=adopt_count+1 WHERE id=?", (application[3],))
        flash('领养完成！请定期进行回访', 'success')
    elif action == 'revoke':
        revoke_reason = request.form.get('revoke_reason', '')
        c.execute("UPDATE adopt_applications SET application_status='revoked', reject_reason=? WHERE id=?",
                  (f'【撤回】{revoke_reason}', app_id))
        c.execute("UPDATE pets SET status='available' WHERE id=?", (application[2],))
        c.execute("UPDATE rescue_stations SET adopt_count=adopt_count-1 WHERE id=?", (application[3],))
        flash('领养已撤回，宠物重新上架', 'warning')

    conn.commit()
    conn.close()
    return redirect(url_for('applications_manage'))


@app.route('/rate_application/<int:app_id>', methods=['POST'])
@login_required
@role_required(['adopter'])
def rate_application(app_id):
    rating = int(request.form['rating'])
    review = request.form['review']

    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()
    c.execute("UPDATE adopt_applications SET rating=?, review=? WHERE id=? AND applicant_id=?",
              (rating, review, app_id, session['user_id']))

    application = c.execute("SELECT station_id FROM adopt_applications WHERE id=?", (app_id,)).fetchone()
    if application:
        c.execute('''UPDATE rescue_stations
                     SET rating = (SELECT AVG(rating) FROM adopt_applications
                                   WHERE station_id=? AND rating IS NOT NULL)
                     WHERE id=?''', (application[0], application[0]))

    conn.commit()
    conn.close()
    flash('评价已提交，感谢您的反馈！', 'success')
    return redirect(url_for('my_applications'))


@app.route('/respond_interview/<int:app_id>', methods=['POST'])
@login_required
@role_required(['adopter'])
def respond_interview(app_id):
    response = request.form['response']
    new_date = request.form.get('new_date', '')
    
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()
    
    application = c.execute("SELECT pet_id, station_id FROM adopt_applications WHERE id=? AND applicant_id=?", 
                           (app_id, session['user_id'])).fetchone()
    
    if not application:
        flash('申请不存在', 'danger')
        conn.close()
        return redirect(url_for('my_applications'))
    
    if response == 'reject':
        c.execute("UPDATE adopt_applications SET application_status='rejected', interview_status='rejected', reject_reason='领养人拒绝面试' WHERE id=?", (app_id,))
        c.execute("UPDATE pets SET status='available' WHERE id=?", (application[0],))
        conn.commit()
        conn.close()
        flash('您已拒绝面试，申请已撤回', 'warning')
        
    elif response == 'accept':
        if new_date:
            c.execute("UPDATE adopt_applications SET interview_date=?, interview_status='accepted' WHERE id=?", (new_date, app_id))
            flash('您已接受面试，时间已调整，请按时参加', 'success')
        else:
            c.execute("UPDATE adopt_applications SET interview_status='accepted' WHERE id=?", (app_id,))
            flash('您已接受面试，请按时参加', 'success')
        conn.commit()
        conn.close()
    
    return redirect(url_for('my_applications'))


@app.route('/visit_records/<int:app_id>')
@login_required
@role_required(['station', 'admin'])
def visit_records(app_id):
    conn = sqlite3.connect('pet_rescue.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    if session['user_type'] == 'admin':
        application = c.execute('''SELECT a.*, p.pet_name, p.pet_type, u.real_name
                                   FROM adopt_applications a
                                   JOIN pets p ON a.pet_id = p.id
                                   JOIN users u ON a.applicant_id = u.id
                                   WHERE a.id=?''',
                               (app_id,)).fetchone()
    else:
        application = c.execute('''SELECT a.*, p.pet_name, p.pet_type, u.real_name
                                  FROM adopt_applications a
                                  JOIN pets p ON a.pet_id = p.id
                                  JOIN users u ON a.applicant_id = u.id
                                  WHERE a.id=? AND a.station_id=?''',
                               (app_id, session['station_id'])).fetchone()

    records = c.execute('''SELECT * FROM visit_records
                           WHERE application_id=?
                           ORDER BY visit_date DESC''', (app_id,)).fetchall()

    conn.close()

    if application:
       return render_template('visit_records.html', application=application, records=records)
    flash('申请不存在', 'danger')
    if session['user_type'] == 'admin':
       return redirect(url_for('admin_applications'))
    else:
       return redirect(url_for('applications_manage'))


@app.route('/add_visit_record/<int:app_id>', methods=['POST'])
@login_required
@role_required(['station'])
def add_visit_record(app_id):
    visit_date = request.form['visit_date']
    visit_type = request.form['visit_type']
    pet_condition = request.form['pet_condition']
    adopter_feedback = request.form['adopter_feedback']
    visit_result = request.form['visit_result']
    next_visit_date = request.form.get('next_visit_date', '')
    staff_name = request.form['staff_name']
    remarks = request.form.get('remarks', '')

    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()

    c.execute('''INSERT INTO visit_records
                 (application_id, station_id, visit_date, visit_type, pet_condition,
                  adopter_feedback, visit_result, next_visit_date, staff_name, remarks)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
              (app_id, session['station_id'], visit_date, visit_type, pet_condition,
               adopter_feedback, visit_result, next_visit_date if next_visit_date else None,
               staff_name, remarks))

    conn.commit()
    conn.close()

    flash('回访记录已添加', 'success')
    return redirect(url_for('visit_records', app_id=app_id))


@app.route('/admin')
@login_required
@role_required(['admin'])
def admin():
    conn = sqlite3.connect('pet_rescue.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    stats = {
        'total_users': c.execute("SELECT COUNT(*) FROM users WHERE user_type!='admin'").fetchone()[0],
        'total_stations': c.execute("SELECT COUNT(*) FROM rescue_stations").fetchone()[0],
        'total_pets': c.execute("SELECT COUNT(*) FROM pets").fetchone()[0],
        'available_pets': c.execute("SELECT COUNT(*) FROM pets WHERE status='available'").fetchone()[0],
        'adopted_pets': c.execute("SELECT COUNT(*) FROM pets WHERE status='adopted'").fetchone()[0],
        'total_applications': c.execute("SELECT COUNT(*) FROM adopt_applications").fetchone()[0],
        'pending_applications': c.execute("SELECT COUNT(*) FROM adopt_applications WHERE application_status IN ('pending', 'interview', 'approved')").fetchone()[0],
        'completed_applications': c.execute("SELECT COUNT(*) FROM adopt_applications WHERE application_status='completed'").fetchone()[0]
    }

    users = c.execute('''SELECT u.*,
                     CASE WHEN u.user_type='station' THEN s.station_name ELSE NULL END as station_name,
                     s.station_phone, s.station_address, s.description
                     FROM users u
                     LEFT JOIN rescue_stations s ON u.id = s.user_id
                     WHERE u.user_type!='admin'
                     ORDER BY u.register_time DESC''').fetchall()

    pets = c.execute('''SELECT p.*, s.station_name
                        FROM pets p JOIN rescue_stations s ON p.station_id = s.id
                        ORDER BY p.create_time DESC LIMIT 20''').fetchall()

    conn.close()
    return render_template('admin.html', stats=stats, users=users, pets=pets)

@app.route('/admin/applications')
@login_required
@role_required(['admin'])
def admin_applications():
    conn = sqlite3.connect('pet_rescue.db')
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    applications = c.execute('''SELECT a.*, p.pet_name, p.pet_type, p.breed, 
                                       u.real_name as applicant_name, u.phone, 
                                       s.station_name
                                FROM adopt_applications a
                                JOIN pets p ON a.pet_id = p.id
                                JOIN users u ON a.applicant_id = u.id
                                JOIN rescue_stations s ON a.station_id = s.id
                                ORDER BY a.apply_time DESC''').fetchall()
    
    conn.close()
    return render_template('admin_applications.html', applications=applications)


@app.route('/admin/update_user/<int:user_id>', methods=['POST'])
@login_required
@role_required(['admin'])
def update_user_status(user_id):
    status = request.form['status']
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()
    c.execute("UPDATE users SET status=? WHERE id=? AND user_type!='admin'", (status, user_id))
    conn.commit()
    conn.close()
    flash('用户状态已更新', 'success')
    return redirect(url_for('admin'))



# 在这里添加新路由 ↓↓↓
@app.route('/admin/update_station/<int:user_id>', methods=['POST'])
@login_required
@role_required(['admin'])
def update_station(user_id):
    station_name = request.form['station_name']
    station_phone = request.form['station_phone']
    station_address = request.form['station_address']
    description = request.form.get('description', '')
    
    conn = sqlite3.connect('pet_rescue.db')
    c = conn.cursor()
    
    c.execute('''UPDATE rescue_stations 
                 SET station_name=?, station_phone=?, station_address=?, description=?
                 WHERE user_id=?''',
              (station_name, station_phone, station_address, description, user_id))
    
    conn.commit()
    conn.close()
    
    flash('救助站信息已更新', 'success')
    return redirect(url_for('admin'))



if __name__ == '__main__':
    if not os.path.exists('pet_rescue.db'):
        init_db()
        print("数据库已初始化！")
    app.run(debug=True, host='127.0.0.1', port=5001)