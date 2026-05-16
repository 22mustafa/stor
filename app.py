import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, jsonify
from werkzeug.utils import secure_filename
import urllib.parse

app = Flask(__name__)

# إعدادات مجلد حفظ صور البضائع
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}

# رقم واتساب صاحب المحل (اكتبه بالصيغة الدولية بدون مفتاح + أو أصفار)
# مثال: 9647700000000
SHOP_WHATSAPP = "9647700000000" 

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def init_db():
    conn = sqlite3.connect('store.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT,
            image_url TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# --- صفحات الموقع ---

# 1. صفحة ويب الزبائن (تصفح وحجز)
@app.route('/')
def index():
    conn = sqlite3.connect('store.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products')
    products = cursor.fetchall()
    conn.close()
    return render_template('index.html', products=products)

# 2. صفحة ويب لوحة تحكم صاحب المتجر
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    conn = sqlite3.connect('store.db')
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form['name']
        price = request.form['price']
        description = request.form['description']
        file = request.files['image']

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            image_url = f'/static/uploads/{filename}'
        else:
            image_url = '/static/uploads/default.png'

        cursor.execute('INSERT INTO products (name, price, description, image_url) VALUES (?, ?, ?, ?)',
                       (name, price, description, image_url))
        conn.commit()
        return redirect(url_for('admin'))

    cursor.execute('SELECT * FROM products')
    products = cursor.fetchall()
    conn.close()
    return render_template('admin.html', products=products)

# 3. مسح بضاعة من لوحة التحكم
@app.route('/admin/delete/<int:product_id>')
def delete_product(product_id):
    conn = sqlite3.connect('store.db')
    cursor = conn.cursor()
    cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

# 4. معالجة الحجز وتوليد رابط الإشعار للواتساب
@app.route('/checkout', methods=['POST'])
def checkout():
    data = request.json
    customer_name = data.get('name')
    customer_phone = data.get('phone')
    customer_address = data.get('address')
    cart_items = data.get('items', [])
    total_price = data.get('total', 0)

    # تجهيز نص رسالة تفاصيل الطلب بشكل مرتب جداً للواتساب والتليغرام
    items_text = ""
    for item in cart_items:
        items_text += f"• {item['name']} (العدد: {item['quantity']}) - {item['price']} د.ع\n"

    msg_template = (
        f"🚨 *طلب حجز جديد من الموقع الإلكتروني!*\n\n"
        f"👤 *الزبون:* {customer_name}\n"
        f"📞 *الهاتف:* {customer_phone}\n"
        f"📍 *العنوان:* {customer_address}\n\n"
        f"📦 *البضائع المحجوزة:*\n{items_text}\n"
        f"💰 *السعر الإجمالي:* {total_price} دينار عراقي"
    )

    # إنشاء رابط الواتساب المباشر
    encoded_msg = urllib.parse.quote(msg_template)
    whatsapp_url = f"https://wa.me/{SHOP_WHATSAPP}?text={encoded_msg}"

    return jsonify({"success": True, "whatsapp_url": whatsapp_url})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)